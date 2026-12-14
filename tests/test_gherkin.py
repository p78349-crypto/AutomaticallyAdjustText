import sys
sys.path.append("src")
from text_formatter import format_reading_text, split_into_short_units, build_breath_segments
from citations import CitationManager
from project_io import save_project, load_project
import tempfile, os

def test_format_line_length():
    txt = "이것은 테스트 문장입니다. 자연스러운 어감을 위해 자동 조절이 필요합니다."
    out = format_reading_text(txt, max_line_length=35, for_tts=False)
    lines = [l for p in out.split("\n\n") for l in p.split("\n")]
    assert all(len(l) <= 35 for l in lines), "line length exceeded"
    print("format line length ok")

def test_split_units():
    txt = "한문 구절을 분절하여 호흡에 맞게 나눕니다."
    units = split_into_short_units(txt, max_len=28)
    assert all(len(u) <= 28 for u in units), "unit too long"
    print("split units ok")

def test_breath_segments():
    txt = "TTS 미리보기를 위해 호흡 단위로 나누어 재생합니다."
    segs = build_breath_segments(txt, target_len=18, min_len=6, max_len=28)
    assert len(segs) > 0
    print("breath segments ok")

def test_citation_toggle():
    cm = CitationManager(auto_insert=True)
    token = cm.add_citation("출처A", page=1)
    assert token.startswith("[참고")
    cm.toggle()
    token2 = cm.add_citation("출처B", page=2)
    assert token2 == ""
    bib = cm.render_bibliography()
    assert "- 출처B" in bib
    print("citation toggle ok")

def test_save_load_assets():
    data = {
        "version": "0.1",
        "auto_insert_citation": True,
        "content": "자산 테스트",
        "citations": [],
        "sources": [{"source":"A","page":1}],
        "assets": {"note.txt": b"hello"}
    }
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "proj.pdhproj")
        save_project(data, path, include_assets=True)
        loaded = load_project(path)
        assert loaded["content"] == data["content"]
        assert loaded.get("sources") == data["sources"]
        assert loaded.get("assets", {}).get("note.txt") == b"hello"
    print("save/load assets ok")

def test_export_speech_json():
    from tts_engine import TTSEngine
    segs = ["안녕", "하세요"]
    js = TTSEngine.to_speech_json(segs)
    import json
    obj = json.loads(js)
    assert obj["type"] == "speech"
    assert len(obj["segments"]) == 2
    print("export speech json ok")

def test_text_file_open_save():
    # Simulate open/save via UI logic: ensure UTF-8 roundtrip works for .txt
    import tempfile, os
    txt = "테스트 텍스트\n두 번째 줄"
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "sample.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(txt)
        # read back like UI does
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="cp949") as f:
                content = f.read()
        assert content == txt
    print("text file open/save ok")

def test_tts_preview_segments():
    # Verify preview builds segments and respects pause
    from text_formatter import build_breath_segments
    base = "TTS 미리보기 테스트 문장입니다. 호흡 단위로 나눠 재생합니다."
    segs = build_breath_segments(base, target_len=18, min_len=6, max_len=28)
    assert len(segs) > 0
    # Ensure each segment length within bounds (approx)
    for s in segs:
        assert 6 <= len(s) <= 28 or len(s) == 0
    print("tts preview segments ok")

if __name__ == "__main__":
    test_format_line_length()
    test_split_units()
    test_breath_segments()
    test_citation_toggle()
    test_save_load_assets()
    test_export_speech_json()
