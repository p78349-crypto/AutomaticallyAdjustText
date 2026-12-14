import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from unittest.mock import patch

from src.ui_app import App
from src.project_io import save_project


class TestUILayout(unittest.TestCase):
    def test_callback_errors_are_visible_without_console(self):
        with patch("src.ui_app.TTSEngine"), \
                patch.object(tk.Tk, "report_callback_exception") as log_error, \
                patch("src.ui_app.messagebox.showerror") as showerror:
            app = App()
            self.addCleanup(app.destroy)
            error = ValueError("실행 오류")
            app.report_callback_exception(ValueError, error, None)
            log_error.assert_called_once_with(ValueError, error, None)
            showerror.assert_called_once_with("오류", "ValueError: 실행 오류")

    def test_action_buttons_are_placed_and_connected(self):
        actions = {
            "불러오기": "load_project",
            "텍스트 열기": "open_text_file",
            "저장": "save_project",
            "자동 조절 결과 저장": "save_adjusted_text",
            "내보내기 JSON": "export_speech_json",
        }
        with ExitStack() as stack:
            stack.enter_context(patch("src.ui_app.TTSEngine"))
            callbacks = {
                name: stack.enter_context(patch.object(App, name))
                for name in actions.values()
            }
            app = App()
            self.addCleanup(app.destroy)

            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)

            buttons = {
                widget.cget("text"): widget
                for widget in descendants(app)
                if widget.winfo_class() in ("TButton", "Canvas")
            }
            for geometry in ("1000x700", "1600x900"):
                with self.subTest(geometry=geometry):
                    app.geometry(geometry)
                    app.update()
                    for text, method in actions.items():
                        button = buttons[text]
                        pane = app.input_text if method in ("load_project", "open_text_file") else app.output_text
                        self.assertTrue(button.winfo_ismapped())
                        self.assertGreaterEqual(button.winfo_rootx(), pane.winfo_rootx())
                        self.assertLessEqual(
                            button.winfo_rootx() + button.winfo_width(),
                            pane.winfo_rootx() + pane.winfo_width(),
                        )
                    self.assertEqual(app.input_text.winfo_rooty(), app.output_text.winfo_rooty())

            for text, method in actions.items():
                buttons[text].invoke()
                callbacks[method].assert_called_once_with()

    def test_opened_filename_tracks_successful_loads(self):
        with TemporaryDirectory() as tmp, patch("src.ui_app.TTSEngine"), \
                patch("src.ui_app.messagebox.showinfo"), \
                patch("src.ui_app.filedialog.askopenfilename") as choose:
            app = App()
            self.addCleanup(app.destroy)
            self.assertEqual(app.source_label.cget("text"), "원본 텍스트")

            text_path = Path(tmp) / "원본.txt"
            text_path.write_text("테스트 내용", encoding="cp949")
            choose.return_value = str(text_path)
            app.open_text_file()
            self.assertEqual(app.source_label.cget("text"), "원본 텍스트: 원본.txt")
            self.assertEqual(app.title(), "AutomaticallyAdjustText - 원본.txt")
            self.assertEqual(app.current_content, "테스트 내용")

            project_path = Path(tmp) / "프로젝트.pdhproj"
            save_project({"content": "프로젝트 내용"}, str(project_path))
            choose.return_value = str(project_path)
            app.load_project()
            self.assertEqual(app.source_label.cget("text"), "원본 텍스트: 프로젝트.pdhproj")
            self.assertEqual(app.title(), "AutomaticallyAdjustText - 프로젝트.pdhproj")
            self.assertEqual(app.current_content, "프로젝트 내용")

            choose.return_value = ""
            app.open_text_file()
            app.load_project()
            choose.return_value = str(Path(tmp) / "missing.txt")
            with self.assertRaises(FileNotFoundError):
                app.open_text_file()
            self.assertEqual(app.source_label.cget("text"), "원본 텍스트: 프로젝트.pdhproj")
            self.assertEqual(app.title(), "AutomaticallyAdjustText - 프로젝트.pdhproj")

    def test_save_dialog_uses_opened_filename(self):
        with TemporaryDirectory() as tmp, patch("src.ui_app.TTSEngine"), \
                patch("src.ui_app.messagebox.showinfo"), \
                patch("src.ui_app.filedialog.askopenfilename") as choose_open, \
                patch("src.ui_app.filedialog.asksaveasfilename", return_value="") as choose_save:
            app = App()
            self.addCleanup(app.destroy)
            app.save_adjusted_text()
            self.assertNotIn("initialfile", choose_save.call_args.kwargs)
            app.save_project()
            self.assertNotIn("initialfile", choose_save.call_args.kwargs)

            text_path = Path(tmp) / "원본.초안.txt"
            text_path.write_text("테스트 내용", encoding="utf-8")
            choose_open.return_value = str(text_path)
            app.open_text_file()
            app.save_adjusted_text()
            self.assertEqual(choose_save.call_args.kwargs["initialfile"], "원본.초안.txt")
            app.save_project()
            self.assertEqual(choose_save.call_args.kwargs["initialfile"], "원본.초안.pdhproj")

            project_path = Path(tmp) / "프로젝트.pdhproj"
            save_project({"content": "프로젝트 내용"}, str(project_path))
            choose_open.return_value = str(project_path)
            app.load_project()
            app.save_adjusted_text()
            self.assertEqual(choose_save.call_args.kwargs["initialfile"], "프로젝트.txt")
            app.save_project()
            self.assertEqual(choose_save.call_args.kwargs["initialfile"], "프로젝트.pdhproj")

            output_path = Path(tmp) / "결과.txt"
            choose_save.return_value = str(output_path)
            app.save_adjusted_text()
            self.assertEqual(output_path.read_text(encoding="utf-8"), app.output_text.get("1.0", "end").strip())

            choose_open.return_value = ""
            app.open_text_file()
            choose_save.return_value = ""
            app.save_adjusted_text()
            self.assertEqual(choose_save.call_args.kwargs["initialfile"], "프로젝트.txt")


if __name__ == "__main__":
    unittest.main()
