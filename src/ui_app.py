import json
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event, Thread
from src.text_formatter import format_reading_text, build_breath_segments
from src.citations import CitationManager
from src.project_io import save_project, load_project
from src.tts_engine import TTSEngine
from src.i18n import (
    SUPPORTED_LANGUAGES,
    get_theme_display_name,
    get_ui_language,
    get_ui_language_name,
    set_ui_language,
    t,
)
from src.theme import THEMES, RoundedButton, apply_ttk_theme

SETTINGS_FILE = (
    Path(sys.executable).resolve().parent / "settings.json"
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1] / "settings.json"
)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.current_theme = "다크"
        self._load_settings()
        self.title("AutomaticallyAdjustText")
        self.geometry("1000x700")
        self.minsize(820, 600)

        self.citation_manager = CitationManager(auto_insert=True)
        self.current_content = ""
        self.opened_path = None
        self.tts_engine = TTSEngine()
        self.rate_var = tk.IntVar(value=170)
        self.pause_var = tk.IntVar(value=200)
        self._tts_stop = Event()
        self._tts_worker = None
        self._tts_rate = 170
        self._all_buttons: list[RoundedButton] = []

        # Toolbar
        toolbar = ttk.Frame(self, padding=5)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        self.auto_insert_var = tk.BooleanVar(value=True)
        self.chk_citation = ttk.Checkbutton(
            toolbar, text=t("chk_citation"), variable=self.auto_insert_var, command=self.toggle_citation
        )
        self.chk_citation.pack(side=tk.LEFT, padx=5)

        self.include_assets_var = tk.BooleanVar(value=False)
        self.chk_assets = ttk.Checkbutton(
            toolbar, text=t("chk_assets"), variable=self.include_assets_var
        )
        self.chk_assets.pack(side=tk.LEFT, padx=5)
        self.help_label = ttk.Label(toolbar, text=t("help_assets"), style="Muted.TLabel")
        self.help_label.pack(side=tk.LEFT, padx=(2, 10))

        self.theme_menu = tk.Menu(self, tearoff=0)
        self.theme_menu_btn = RoundedButton(
            toolbar, text=f"{t('theme_btn')} ▾", width=104, height=28, menu=self.theme_menu
        )
        self.theme_menu_btn.pack(side=tk.RIGHT, padx=(4, 4))

        self.lang_menu = tk.Menu(self, tearoff=0)
        for code, name in SUPPORTED_LANGUAGES:
            self.lang_menu.add_command(
                label=name, command=lambda c=code: self._select_language(c)
            )
        self.lang_menu_btn = RoundedButton(
            toolbar, text=f"{get_ui_language_name()} ▾", width=116, height=28, menu=self.lang_menu
        )
        self.lang_menu_btn.pack(side=tk.RIGHT, padx=(4, 2))

        tts_toolbar = ttk.Frame(self, padding=(5, 0, 5, 0))
        tts_toolbar.pack(side=tk.TOP, anchor=tk.E)
        self.rate_label = ttk.Label(tts_toolbar, text=t("lbl_rate"))
        self.rate_label.pack(side=tk.LEFT, padx=(10, 2))
        ttk.Spinbox(
            tts_toolbar, from_=80, to=300, width=5, textvariable=self.rate_var, command=self.update_tts_rate
        ).pack(side=tk.LEFT)
        self.pause_label = ttk.Label(tts_toolbar, text=t("lbl_pause"))
        self.pause_label.pack(side=tk.LEFT, padx=(10, 2))
        ttk.Spinbox(tts_toolbar, from_=0, to=1000, width=6, textvariable=self.pause_var).pack(side=tk.LEFT)
        self.tts_preview_btn = RoundedButton(
            tts_toolbar, text=t("btn_tts_preview"), width=112, height=28, accent=True, command=self.preview_tts
        )
        self.tts_preview_btn.pack(side=tk.LEFT, padx=5)
        self.tts_stop_btn = RoundedButton(
            tts_toolbar, text=t("btn_tts_stop"), width=92, height=28, command=self.stop_tts
        )
        self.tts_stop_btn.pack(side=tk.LEFT, padx=2)

        # Main panes
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        left_frame = ttk.Frame(paned)
        right_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)
        paned.add(right_frame, weight=1)

        left_actions = ttk.Frame(left_frame)
        left_actions.pack(fill=tk.X, pady=(0, 4))
        self.load_btn = RoundedButton(
            left_actions, text=t("btn_load"), width=96, height=28, command=self.load_project
        )
        self.load_btn.pack(side=tk.LEFT, padx=4)
        self.open_txt_btn = RoundedButton(
            left_actions, text=t("btn_open_txt"), width=104, height=28, command=self.open_text_file
        )
        self.open_txt_btn.pack(side=tk.LEFT, padx=4)

        right_actions = ttk.Frame(right_frame)
        right_actions.pack(fill=tk.X, pady=(0, 4))
        self.save_btn = RoundedButton(
            right_actions, text=t("btn_save"), width=84, height=28, accent=True, command=self.save_project
        )
        self.save_btn.pack(side=tk.LEFT, padx=4)
        self.save_adj_btn = RoundedButton(
            right_actions, text=t("btn_save_adj"), width=142, height=28, command=self.save_adjusted_text
        )
        self.save_adj_btn.pack(side=tk.LEFT, padx=4)
        self.export_btn = RoundedButton(
            right_actions, text=t("btn_export_json"), width=114, height=28, command=self.export_speech_json
        )
        self.export_btn.pack(side=tk.LEFT, padx=4)

        self.source_label = ttk.Label(left_frame, text=t("lbl_source"), width=40)
        self.source_label.pack(anchor=tk.W)
        self.input_text = tk.Text(left_frame, wrap=tk.WORD)
        self.input_text.pack(fill=tk.BOTH, expand=True)
        self.input_text.bind("<KeyRelease>", self.on_change)

        self.output_label = ttk.Label(right_frame, text=t("lbl_output"))
        self.output_label.pack(anchor=tk.W)
        self.output_text = tk.Text(right_frame, wrap=tk.WORD)
        self.output_text.pack(fill=tk.BOTH, expand=True)

        # Bibliography
        bib_frame = ttk.Frame(self, padding=5)
        bib_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.bib_label = ttk.Label(bib_frame, text=t("lbl_bib"))
        self.bib_label.pack(anchor=tk.W)
        self.bib_text = tk.Text(bib_frame, height=6, wrap=tk.WORD)
        self.bib_text.pack(fill=tk.X)

        self._all_buttons = [
            self.theme_menu_btn, self.lang_menu_btn,
            self.tts_preview_btn, self.tts_stop_btn,
            self.load_btn, self.open_txt_btn,
            self.save_btn, self.save_adj_btn, self.export_btn,
        ]
        self._rebuild_theme_menu()
        self._apply_theme(self.current_theme)

    def _load_settings(self) -> None:
        if not SETTINGS_FILE.is_file():
            return
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("language"):
                    set_ui_language(str(data["language"]))
                if data.get("theme") in THEMES:
                    self.current_theme = str(data["theme"])
        except Exception:
            pass

    def _save_settings(self) -> None:
        try:
            data = {"language": get_ui_language(), "theme": self.current_theme}
            SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _rebuild_theme_menu(self) -> None:
        self.theme_menu.delete(0, tk.END)
        for key in THEMES:
            label = get_theme_display_name(key)
            if key == self.current_theme:
                label = f"✓ {label}"
            self.theme_menu.add_command(label=label, command=lambda k=key: self._select_theme(k))

    def _select_theme(self, name: str) -> None:
        if name in THEMES:
            self.current_theme = name
            self._apply_theme(name)
            self._rebuild_theme_menu()
            self._save_settings()

    def _apply_theme(self, name: str) -> None:
        colors = apply_ttk_theme(self, name)
        for btn in self._all_buttons:
            btn.apply_theme(colors, colors["bg"])
        for txt in (self.input_text, self.output_text, self.bib_text):
            txt.configure(
                bg=colors["input"],
                fg=colors["fg"],
                insertbackground=colors["fg"],
                selectbackground=colors["accent"],
                selectforeground=colors["accent_fg"],
                highlightthickness=1,
                highlightbackground=colors["border"],
                relief="flat",
            )

    def _select_language(self, code: str) -> None:
        set_ui_language(code)
        self._apply_language()
        self._rebuild_theme_menu()
        self._save_settings()

    def _apply_language(self) -> None:
        self.chk_citation.config(text=t("chk_citation"))
        self.chk_assets.config(text=t("chk_assets"))
        self.help_label.config(text=t("help_assets"))
        self.theme_menu_btn.config(text=f"{t('theme_btn')} ▾")
        self.lang_menu_btn.config(text=f"{get_ui_language_name()} ▾")
        self.rate_label.config(text=t("lbl_rate"))
        self.pause_label.config(text=t("lbl_pause"))
        self.tts_preview_btn.config(text=t("btn_tts_preview"))
        self.tts_stop_btn.config(text=t("btn_tts_stop"))
        self.load_btn.config(text=t("btn_load"))
        self.open_txt_btn.config(text=t("btn_open_txt"))
        self.save_btn.config(text=t("btn_save"))
        self.save_adj_btn.config(text=t("btn_save_adj"))
        self.export_btn.config(text=t("btn_export_json"))
        if self.opened_path is None:
            self.source_label.config(text=t("lbl_source"))
        else:
            self.source_label.config(text=t("lbl_source_file", self.opened_path.name))
        self.output_label.config(text=t("lbl_output"))
        self.bib_label.config(text=t("lbl_bib"))

    def report_callback_exception(self, exc, value, tb):
        super().report_callback_exception(exc, value, tb)
        messagebox.showerror(t("title_err"), f"{exc.__name__}: {value}")

    def on_change(self, event=None):
        self.current_content = self.input_text.get("1.0", tk.END).strip()
        # 동기화
        self.citation_manager.auto_insert = self.auto_insert_var.get()
        formatted = format_reading_text(self.current_content, max_line_length=35, for_tts=False)
        # 데모용: 첫 입력 시 기본 인용 생성
        if self.auto_insert_var.get() and not self.citation_manager.citations:
            self.citation_manager.add_citation("데모 출처", page=1)
        # 토큰 표시/숨김
        if self.auto_insert_var.get() and self.citation_manager.citations:
            tokens = " ".join([c["token"] for c in self.citation_manager.citations if c["token"]])
            if tokens:
                formatted = formatted + "\n\n" + tokens
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", formatted)
        self.update_bibliography()
    
    def toggle_citation(self):
        self.citation_manager.toggle()
        self.on_change()
    
    def update_bibliography(self):
        bib = self.citation_manager.render_bibliography()
        self.bib_text.delete("1.0", tk.END)
        self.bib_text.insert("1.0", bib)

    def _show_opened_filename(self, path):
        self.opened_path = Path(path)
        filename = self.opened_path.name
        self.source_label.config(text=t("lbl_source_file", filename))
        self.title(f"AutomaticallyAdjustText - {filename}")

    def _initial_save_options(self, extension):
        if self.opened_path is None:
            return {}
        return {"initialfile": f"{self.opened_path.stem}{extension}"}
    
    def save_project(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".pdhproj", filetypes=[("PDH Project","*.pdhproj")],
            **self._initial_save_options(".pdhproj")
        )
        if not path:
            return
        # Build sources list from citations for inclusion
        sources_list = []
        seen = set()
        for c in self.citation_manager.citations:
            key = (c.get("source"), c.get("page"))
            if key not in seen:
                seen.add(key)
                sources_list.append({"source": c.get("source"), "page": c.get("page")})
        project_data = {
            "version": "0.1",
            "auto_insert_citation": self.auto_insert_var.get(),
            "content": self.current_content,
            "citations": self.citation_manager.citations,
            "sources": sources_list if self.include_assets_var.get() else [],
            "assets": {}  # placeholder for future asset files
        }
        save_project(project_data, path, include_assets=self.include_assets_var.get())
        messagebox.showinfo("저장", f"프로젝트가 저장되었습니다: {path}")
    
    def open_text_file(self):
        path = filedialog.askopenfilename(filetypes=[("Text files","*.txt"), ("All files","*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            # fallback to cp949 for Korean legacy files
            with open(path, "r", encoding="cp949") as f:
                text = f.read()
        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", text)
        self.on_change()
        self._show_opened_filename(path)
        messagebox.showinfo("텍스트 열기", f"파일을 불러왔습니다: {path}")

    def save_adjusted_text(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text files","*.txt")],
            **self._initial_save_options(".txt")
        )
        if not path:
            return
        try:
            content = self.output_text.get("1.0", tk.END).strip()
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("저장 완료", f"자동 조절 결과를 저장했습니다: {path}")
        except Exception as e:
            messagebox.showerror("저장 오류", str(e))

    def load_project(self):
        path = filedialog.askopenfilename(filetypes=[("PDH Project","*.pdhproj")])
        if not path:
            return
        data = load_project(path)
        self.current_content = data.get("content", "")
        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", self.current_content)
        # Restore meta auto_insert flag from project meta if present
        meta_auto = data.get("_meta", {}).get("auto_insert_citation")
        if meta_auto is not None:
            self.auto_insert_var.set(bool(meta_auto))
        else:
            self.auto_insert_var.set(data.get("auto_insert_citation", True))
        # Restore citations and sources
        self.citation_manager.citations = data.get("citations", [])
        # If sources present, ensure citation entries exist for them (demo)
        sources = data.get("sources", [])
        if sources:
            # rebuild simple citations from sources if missing
            existing_sources = {c.get("source") for c in self.citation_manager.citations}
            for s in sources:
                src_name = s.get("source")
                if src_name and src_name not in existing_sources:
                    self.citation_manager.add_citation(src_name, page=s.get("page"))
        self.on_change()
        self._show_opened_filename(path)
        messagebox.showinfo("불러오기", "프로젝트를 불러왔습니다.")
    
    def update_tts_rate(self):
        try:
            self._tts_rate = int(self.rate_var.get())
            if self._tts_worker is None or not self._tts_worker.is_alive():
                self.tts_engine.set_rate(self._tts_rate)
        except Exception:
            pass

    def stop_tts(self):
        self._tts_stop.set()

    def _save_preview_text(self, segments):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files","*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(segments))
            messagebox.showinfo("텍스트 저장", f"미리보기 텍스트가 저장되었습니다: {path}")
        except Exception as e:
            messagebox.showerror("저장 오류", str(e))

    def preview_tts(self):
        if self._tts_worker is not None and self._tts_worker.is_alive():
            messagebox.showinfo("TTS 미리보기", "현재 재생을 정지한 후 다시 시도하세요.")
            return
        base = format_reading_text(self.current_content, max_line_length=35, for_tts=True)
        segments = build_breath_segments(base, target_len=18, min_len=6, max_len=28)
        if not segments:
            messagebox.showinfo("TTS 미리보기", "미리볼 내용이 없습니다.")
            return
        self.update_tts_rate()
        pause_ms = int(self.pause_var.get())
        win = tk.Toplevel(self)
        win.title("TTS 미리보기")
        win.geometry("900x650")
        worker = None

        def stop_preview():
            if worker is not None and self._tts_worker is worker and worker.is_alive():
                self.stop_tts()

        def close_preview():
            stop_preview()
            win.destroy()

        preview_toolbar = ttk.Frame(win, padding=3)
        preview_toolbar.pack(side=tk.TOP, fill=tk.X)
        colors = apply_ttk_theme(win, self.current_theme)
        p_save_btn = RoundedButton(
            preview_toolbar, text=t("btn_save_txt"), width=104, height=28,
            command=lambda: self._save_preview_text(segments)
        )
        p_save_btn.apply_theme(colors, colors["bg"])
        p_save_btn.pack(side=tk.LEFT, padx=2)
        p_stop_btn = RoundedButton(
            preview_toolbar, text=t("btn_tts_stop"), width=92, height=28,
            command=stop_preview
        )
        p_stop_btn.apply_theme(colors, colors["bg"])
        p_stop_btn.pack(side=tk.LEFT, padx=2)
        frame = ttk.Frame(win)
        frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        listbox = tk.Listbox(
            frame, font=("Malgun Gothic", 10),
            bg=colors["input"], fg=colors["fg"],
            selectbackground=colors["accent"], selectforeground=colors["accent_fg"],
        )
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        for i, s in enumerate(segments, 1):
            listbox.insert(tk.END, f"{i:03d} | {s}")
        status = tk.Label(win, text="준비 중...", anchor=tk.W)
        status.pack(fill=tk.X, padx=5)
        progress = ttk.Progressbar(win, mode='determinate')
        progress.pack(fill=tk.X, padx=5, pady=2)
        total = len(segments)
        progress['maximum'] = total

        win.protocol("WM_DELETE_WINDOW", close_preview)
        if self.tts_engine.backend == "pyttsx3" and self.tts_engine.engine is None:
            status.config(text="TTS 엔진을 사용할 수 없습니다.")
            messagebox.showerror("TTS 오류", f"TTS 엔진을 사용할 수 없습니다: {self.tts_engine.initialization_error}")
            return

        self._tts_stop.clear()
        self.tts_preview_btn.config(state=tk.DISABLED)
        updates = SimpleQueue()

        def play():
            try:
                for idx, seg in enumerate(segments):
                    if self._tts_stop.is_set():
                        break
                    updates.put(("progress", idx))
                    self.tts_engine.set_rate(self._tts_rate)
                    self.tts_engine.speak(seg)
                    if self._tts_stop.wait(pause_ms / 1000.0):
                        break
            except Exception as e:
                updates.put(("error", f"{type(e).__name__}: {e}"))
            finally:
                updates.put(("finished", self._tts_stop.is_set()))

        playback_error = None

        def poll_updates():
            nonlocal playback_error
            latest = None
            error = None
            finished = None
            while True:
                try:
                    kind, value = updates.get_nowait()
                except Empty:
                    break
                if kind == "progress":
                    latest = value
                elif kind == "error":
                    error = value
                    playback_error = value
                else:
                    finished = value

            if win.winfo_exists():
                if latest is not None:
                    listbox.selection_clear(0, tk.END)
                    listbox.selection_set(latest)
                    listbox.see(latest)
                    status.config(text=f"재생 중... {latest + 1}/{total}")
                    progress['value'] = latest + 1
                if finished is not None:
                    status.config(text="오류" if playback_error else "정지됨" if finished else "완료")
                    if not finished and not playback_error:
                        progress['value'] = total
            if error:
                messagebox.showerror("TTS 오류", f"재생 중 오류가 발생했습니다: {error}")
            if finished is not None:
                self.tts_preview_btn.config(state=tk.NORMAL)
            else:
                self.after(50, poll_updates)

        worker = Thread(target=play, daemon=True)
        self._tts_worker = worker
        worker.start()
        self.after(50, poll_updates)

    def export_speech_json(self):
        segments = build_breath_segments(self.current_content, target_len=18, min_len=6, max_len=28)
        if not segments:
            messagebox.showinfo("내보내기", "내보낼 내용이 없습니다.")
            return
        pause_ms = int(self.pause_var.get())
        json_str = TTSEngine.to_speech_json(segments, pause_ms=pause_ms)
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(json_str)
        messagebox.showinfo("내보내기", f"TTS JSON 저장 완료: {path}")

if __name__ == "__main__":
    app = App()
    app.mainloop()
