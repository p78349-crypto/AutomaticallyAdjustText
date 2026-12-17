"""AutomaticallyAdjustText entry point."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _selftest() -> int:
    from src.citations import CitationManager
    from src.project_io import load_project, save_project
    from src.text_formatter import build_breath_segments, format_reading_text
    from src.tts_engine import TTSEngine
    from src.ui_app import App, SETTINGS_FILE

    sample = "안녕하세요. 반갑습니다. 오늘 날씨가 정말 좋습니다. 산책을 나가볼까요?"
    formatted = format_reading_text(sample)
    segments = build_breath_segments(formatted, target_len=18, min_len=6, max_len=28)
    if not formatted or not segments:
        raise RuntimeError("Text formatting failed")

    cm = CitationManager(auto_insert=True)
    token = cm.add_citation("테스트 출처", 1)
    bib = cm.render_bibliography()
    if token != "[참고001]" or "[참고001]" not in bib:
        raise RuntimeError("Citation processing failed")

    with tempfile.TemporaryDirectory() as td:
        proj_path = Path(td) / "sample.pdhproj"
        save_project({"content": formatted}, str(proj_path))
        loaded = load_project(str(proj_path))
        content = loaded.get("content") or loaded.get("project", {}).get("content")
        if content != formatted:
            raise RuntimeError("Project round-trip failed")

    tts = TTSEngine()
    if tts.engine is None:
        raise RuntimeError(f"TTS init failed: {tts.initialization_error}")

    app = App()
    try:
        app.withdraw()
        app.update_idletasks()
        if getattr(sys, "frozen", False):
            expected = Path(sys.executable).resolve().parent / "settings.json"
            if SETTINGS_FILE != expected:
                raise RuntimeError(f"Settings path mismatch: {SETTINGS_FILE} != {expected}")
    finally:
        app.destroy()

    print("SELFTEST OK")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        try:
            return _selftest()
        except Exception as exc:
            log_dir = (
                Path(sys.executable).resolve().parent
                if getattr(sys, "frozen", False)
                else Path(__file__).resolve().parent
            )
            (log_dir / "selftest.log").write_text(str(exc), encoding="utf-8")
            return 1
    from src.ui_app import App

    app = App()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
