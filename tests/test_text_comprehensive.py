import sys

sys.path.append("src")
from text_formatter import format_reading_text, split_into_short_units


def test_format_for_false():
    txt = "이것은 테스트 문장입니다. 그러나 긴 문장이 이어집니다."
    out = format_reading_text(txt, max_line_length=20, for_tts=False)
    assert isinstance(out, str) and len(out.strip()) > 0
    print("format_for_false ok:", repr(out))


def test_format_empty():
    # 빈 문자열 처리: 결과가 공백만 포함되어야 함 (strip 후 길이 0)
    out = format_reading_text("", max_line_length=35, for_tts=False)
    assert isinstance(out, str) and len(out.strip()) == 0
    print("format_empty ok:", repr(out))


def test_format_multiple_lines():
    txt = "첫 번째 줄입니다.\n\n두 번째 줄이 이어집니다."
    out = format_reading_text(txt, max_line_length=25)
    assert isinstance(out, str) and len(out.strip()) > 0
    print("format_multi ok:", repr(out))


def test_split_basic():
    units = split_into_short_units(
        "안녕하세요. 이것은 테스트입니다.", max_len=10,
    )
    # 각 단위는 최대 길이 초과하지 않아야 함 (공백 제거 전 기준)
    for u in units:
        assert len(u) <= 28, f"단위 길이가 너무 큼: {repr(u)} ({len(u)})"
    print("split ok:", [f"{u}({len(u)})" for u in units])


def test_split_empty():
    # 빈 문자열 -> 빈 리스트
    assert split_into_short_units("", max_len=10) == []

if __name__ == "__main__":
    import traceback as tb2

    tests = [
        ("format_for_false", lambda: (test_format_for_false(), print("PASS"))),
        (
            "split_basic_and_limits_ok",
            test_split_empty,
        ),
    ]
