import gc
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from src.ui_app import App


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class TestTTSPreview(unittest.TestCase):
    def wait_until(self, app, predicate, timeout=5):
        deadline = time.monotonic() + timeout

        def check():
            if predicate() or time.monotonic() >= deadline:
                app.quit()
            else:
                app.after(10, check)

        app.after(10, check)
        app.mainloop()
        self.assertTrue(predicate(), "TTS 작업이 시간 내에 완료되지 않았습니다")
        app._tts_worker.join(timeout=1)
        self.assertFalse(app._tts_worker.is_alive())

    def test_preview_plays_and_saves_more_than_500_segments(self):
        segments = [f"구간 {i}" for i in range(601)]
        engine = Mock(backend="pyttsx3", engine=object())
        with TemporaryDirectory() as tmp, \
                patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=segments), \
                patch("src.ui_app.messagebox.showinfo"), \
                patch("src.ui_app.filedialog.asksaveasfilename", return_value=str(Path(tmp) / "preview.txt")):
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.pause_var.set(0)
            app.preview_tts()
            win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            widgets = list(descendants(win))
            listbox = next(w for w in widgets if isinstance(w, tk.Listbox))
            save = next(w for w in widgets if w.winfo_class() in ("TButton", "Canvas") and w.cget("text") == "텍스트 저장")
            self.assertEqual(listbox.size(), 601)
            save.invoke()
            self.assertEqual((Path(tmp) / "preview.txt").read_text(encoding="utf-8").splitlines(), segments)

            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")
            self.assertEqual([call.args[0] for call in engine.speak.call_args_list], segments)
            status = next(w for w in widgets if isinstance(w, tk.Label))
            self.assertEqual(status.cget("text"), "완료")

    def test_stop_waits_for_current_segment_and_prevents_next(self):
        entered = threading.Event()
        release = threading.Event()

        def speak(_):
            entered.set()
            if not release.wait(5):
                raise TimeoutError("test did not release speech")

        engine = Mock(backend="pyttsx3", engine=object())
        engine.speak.side_effect = speak
        with patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=["첫 구간", "두 번째 구간"]):
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.pause_var.set(0)
            app.preview_tts()
            try:
                self.assertTrue(entered.wait(2))
                app.stop_tts()
            finally:
                release.set()
            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")
            engine.speak.assert_called_once_with("첫 구간")
            win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            status = next(w for w in descendants(win) if isinstance(w, tk.Label))
            self.assertEqual(status.cget("text"), "정지됨")

    def test_playback_error_is_reported(self):
        engine = Mock(backend="pyttsx3", engine=object())
        engine.speak.side_effect = RuntimeError("음성 장치 오류")
        with patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=["구간"]), \
                patch("src.ui_app.messagebox.showerror") as showerror:
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.pause_var.set(0)
            app.preview_tts()
            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")
            showerror.assert_called_once()
            self.assertIn("음성 장치 오류", showerror.call_args.args[1])
            win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            status = next(w for w in descendants(win) if isinstance(w, tk.Label))
            self.assertEqual(status.cget("text"), "오류")

    def test_closing_old_preview_does_not_stop_new_playback(self):
        entered = threading.Event()
        release = threading.Event()
        engine = Mock(backend="pyttsx3", engine=object())
        with patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=["구간"]):
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.pause_var.set(0)
            app.preview_tts()
            old_win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")

            def speak(_):
                entered.set()
                if not release.wait(5):
                    raise TimeoutError("test did not release speech")

            engine.speak.side_effect = speak
            app.preview_tts()
            try:
                self.assertTrue(entered.wait(2))
                app.tk.call(old_win.protocol("WM_DELETE_WINDOW"))
                self.assertFalse(app._tts_stop.is_set())
            finally:
                release.set()
            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")

    def test_closing_active_preview_stops_playback(self):
        entered = threading.Event()
        release = threading.Event()
        engine = Mock(backend="pyttsx3", engine=object())

        def speak(_):
            entered.set()
            if not release.wait(5):
                raise TimeoutError("test did not release speech")

        engine.speak.side_effect = speak
        with patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=["첫 구간", "두 번째 구간"]):
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.pause_var.set(0)
            app.preview_tts()
            win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            try:
                self.assertTrue(entered.wait(2))
                app.tk.call(win.protocol("WM_DELETE_WINDOW"))
            finally:
                release.set()
            self.wait_until(app, lambda: str(app.tts_preview_btn.cget("state")) == "normal")
            engine.speak.assert_called_once_with("첫 구간")

    def test_missing_engine_reports_error_but_preview_can_be_saved(self):
        engine = Mock(backend="pyttsx3", engine=None, initialization_error="backend missing")
        with patch("src.ui_app.TTSEngine", return_value=engine), \
                patch("src.ui_app.build_breath_segments", return_value=["구간"]), \
                patch("src.ui_app.messagebox.showerror") as showerror, \
                patch.object(App, "_save_preview_text") as save:
            app = App()
            self.addCleanup(gc.collect)
            self.addCleanup(app.destroy)
            app.current_content = "내용"
            app.preview_tts()
            showerror.assert_called_once()
            self.assertIn("backend missing", showerror.call_args.args[1])
            win = next(w for w in app.winfo_children() if isinstance(w, tk.Toplevel))
            button = next(w for w in descendants(win) if w.winfo_class() in ("TButton", "Canvas") and w.cget("text") == "텍스트 저장")
            button.invoke()
            save.assert_called_once_with(["구간"])
            engine.speak.assert_not_called()


if __name__ == "__main__":
    unittest.main()
