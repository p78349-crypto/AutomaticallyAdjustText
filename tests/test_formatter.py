import sys
sys.path.append("src")
from text_formatter import format_reading_text, split_into_short_units, build_breath_segments

def test_format():
    txt = "이것은 테스트 문장입니다. 그러나 긴 문장이 이어집니다."
    out = format_reading_text(txt, max_line_length=20, for_tts=False)
    assert isinstance(out, str) and len(out) > 0
    print("format ok")

def test_split():
    units = split_into_short_units("안녕하세요. 이것은 테스트입니다.", max_len=10)
    assert len(units) >= 1
    print("split ok", units)

def test_breath():
    segs = build_breath_segments("그러나, 따라서, 그러므로 문장이 이어집니다.")
    assert isinstance(segs, list) and len(segs) > 0
    print("breath ok", segs)

def test_format_natural_pause_and_connector():
    assert format_reading_text("하나 둘, 셋 넷", max_line_length=8) == "하나 둘,\n셋 넷"
    assert format_reading_text("하나 다 다음단어", max_line_length=5) == "하나 다 다음단어"

def test_format_tts_and_long_word():
    assert format_reading_text("하나 그러나 다음 문장입니다.", for_tts=True) == "하나 그러나, 다음 문장입니다."
    assert format_reading_text("아주긴단어", max_line_length=2) == "아주긴단어"

def test_connected_phrases_stay_together():
    cases = [
        ("긴 이야기를 듣는데 다음 장면이 이어집니다", "듣는데 다음"),
        ("긴 이야기가 좋지만 다음 장면이 이어집니다", "좋지만 다음"),
        ("긴 이야기를 읽으면서 다음 장면이 이어집니다", "읽으면서 다음"),
        ("긴 이야기를 읽고 다음 장면이 이어집니다", "읽고 다음"),
        ("긴 이야기를 읽어서 다음 장면이 이어집니다", "읽어서 다음"),
        ("긴 이야기를 찾아서 다음 장면이 이어집니다", "찾아서 다음"),
        ("오래된 물건이 사람의 손에 들려 있습니다", "사람의 손에 들려"),
        ("긴 이야기를 살펴 보고 있습니다", "살펴 보고"),
    ]
    for text, phrase in cases:
        lines = format_reading_text(text, max_line_length=12).splitlines()
        assert any(phrase in line for line in lines), (text, lines)
        segments = build_breath_segments(text, target_len=10, min_len=2, max_len=12)
        assert any(phrase in segment for segment in segments), (text, segments)

def test_tts_preserves_connected_ending_without_inserting_pause():
    for ending in ("듣는데", "좋지만", "읽으면서", "읽고", "찾아서", "읽어서", "안그런데", "피하지만"):
        text = f"이야기를 {ending} 다음 장면이 이어집니다."
        assert format_reading_text(text, for_tts=True) == text
    punctuated = "이야기를 듣는데, 다음 장면이 이어집니다."
    assert format_reading_text(punctuated, for_tts=True) == punctuated

def test_connected_phrases_respect_reasonable_length_limits():
    text = "앞부분 사람의 손에 아주아주아주아주아주긴단어가 이어집니다"
    lines = format_reading_text(text, max_line_length=12).splitlines()
    segments = build_breath_segments(text, target_len=10, min_len=2, max_len=12)
    assert " ".join(lines) == text
    assert " ".join(segments) == text
    assert all(len(line) <= 20 or len(line.split()) == 1 for line in lines)
    assert all(len(segment) <= 16 or len(segment.split()) == 1 for segment in segments)

if __name__ == "__main__":
    test_format()
    test_split()
    test_breath()
    test_format_natural_pause_and_connector()
    test_format_tts_and_long_word()
    test_connected_phrases_stay_together()
    test_tts_preserves_connected_ending_without_inserting_pause()
    test_connected_phrases_respect_reasonable_length_limits()
