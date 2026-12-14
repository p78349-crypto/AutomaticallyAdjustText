import re

_CONNECTED_END_RE = re.compile(r'[가-힣]+(?:는데|지만|면서|고|아서|어서|으며|며|니까|므로|다가|도록|려고|에서|에게|께|으로|로|의|에)$')
_AUXILIARY_RE = re.compile(r'^(?:있|없|보|주|두|가|오|하|버리|놓|드리|되)(?:다|고|는|는데|지만|면서|아서|어서|어|아|요|면|니|지|겠|었|았|습니다)')


def _connected_boundary(left: str, right: str) -> bool:
    return bool(
        _CONNECTED_END_RE.fullmatch(left)
        or (re.search(r'[아어여펴켜셔져혀쳐려고게지]$', left) and _AUXILIARY_RE.match(right))
    )


def _keep_connected_tail(line: str, word: str, limit: int, allowance: int):
    words = line.split(' ')
    if not _connected_boundary(words[-1], word):
        return None

    start = len(words) - 1
    while start > 0 and _connected_boundary(words[start - 1], words[start]):
        start -= 1
    prefix = ' '.join(words[:start])
    tail = ' '.join(words[start:] + [word])

    if prefix and len(tail) <= limit:
        return prefix, tail
    combined = f"{line} {word}"
    if len(combined) <= limit + allowance:
        return '', combined
    if prefix and len(tail) <= limit + allowance:
        return prefix, tail
    return None


def format_reading_text(text: str, max_line_length: int = 40, for_tts: bool = False) -> str:
    """
    자연스러운 어감과 가독성을 위해 문장을 의미 단위로 자동 배열합니다.
    - max_line_length: 한 줄당 권장 최대 글자 수 (시각적 리딩북용)
    - for_tts: True일 경우 TTS 자연스러운 호흡을 위한 쉼표/휴지기 보정 적용
    """
    open_bracket_re = re.compile(r'[\(\[\{“"‘]')
    close_bracket_start_re = re.compile(r'^[\]\)\}\.”’]')

    paragraphs = text.split('\n\n')
    formatted_paragraphs = []

    for para in paragraphs:
        clean_para = re.sub(r'\s+', ' ', para).strip()
        if not clean_para:
            formatted_paragraphs.append('')
            continue

        sentences = re.split(r'(?<=[.!?])\s+(?=[가-힣A-Za-z0-9“"\'])', clean_para)
        processed_sentences = []

        for sent in sentences:
            if for_tts:
                sent = re.sub(r'(?<![가-힣])(하지만|그러나|따라서|그러므로|그런데|즉)\s+', r'\1, ', sent)
                processed_sentences.append(sent)
            else:
                words = sent.split(' ')
                lines = []
                current_line = ""
                i = 0
                min_len = int(max_line_length * 0.6)
                while i < len(words):
                    word = words[i]
                    add_len = len(word) + (1 if current_line else 0)

                    # closing bracket should stay with previous line
                    if current_line and close_bracket_start_re.match(word):
                        if len(current_line) + add_len <= max_line_length + 8:
                            current_line = f"{current_line} {word}".strip()
                            i += 1
                            continue

                    if len(current_line) + add_len <= max_line_length:
                        current_line = f"{current_line} {word}".strip()
                        i += 1
                        if len(current_line) >= min_len and re.search(r'(,|요)$', current_line):
                            lines.append(current_line)
                            current_line = ""
                        continue

                    if not current_line:
                        current_line = word
                        i += 1
                        continue

                    connected = _keep_connected_tail(current_line, word, max_line_length, 6)
                    if connected is not None:
                        prefix, current_line = connected
                        if prefix:
                            lines.append(prefix)
                        i += 1
                        continue

                    if re.search(r'(다|요)$', current_line) and len(current_line) + add_len <= max_line_length + 6:
                        current_line = f"{current_line} {word}".strip()
                        i += 1
                        continue

                    # avoid orphan short tail (<=4 chars)
                    if len(word) <= 4 and len(current_line) + add_len <= max_line_length + 8:
                        current_line = f"{current_line} {word}".strip()
                        i += 1
                        continue

                    # avoid breaking after opening bracket
                    if open_bracket_re.search(current_line):
                        if len(current_line) + add_len <= max_line_length + 6:
                            current_line = f"{current_line} {word}".strip()
                            i += 1
                            continue

                    # finalize line only if it's long enough, otherwise force merge to avoid too short lines
                    if len(current_line) >= min_len:
                        lines.append(current_line)
                        current_line = ""
                    else:
                        current_line = f"{current_line} {word}".strip()
                        i += 1
                        continue

                if current_line:
                    lines.append(current_line)
                processed_sentences.append('\n'.join(lines))

        separator = ' ' if for_tts else '\n'
        formatted_paragraphs.append(separator.join(processed_sentences))

    return '\n\n'.join(formatted_paragraphs)


def split_into_short_units(text: str, max_len: int = 28) -> list[str]:
    text = re.sub(r"=+\s*\S+\.(?:jpg|jpeg|png|webp)\s*=+", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    raw_units = re.split(
        r"(?<=[。，、；：！？\.?!,;:…])|(?<=[也矣焉哉乎耳而已])",
        text
    )

    short_units: list[str] = []
    for unit in raw_units:
        unit = unit.strip()
        if not unit:
            continue
        if len(unit) <= max_len:
            short_units.append(unit)
        else:
            if " " in unit:
                words = unit.split(" ")
                buf = ""
                for w in words:
                    candidate = f"{buf} {w}".strip() if buf else w
                    if len(candidate) <= max_len:
                        buf = candidate
                    else:
                        if buf:
                            short_units.append(buf)
                        buf = w
                if buf:
                    short_units.append(buf)
            else:
                for i in range(0, len(unit), max_len):
                    short_units.append(unit[i : i + max_len])
    return short_units


def build_breath_segments(text: str, target_len: int = 18, min_len: int = 6, max_len: int = 28) -> list[str]:
    text = re.sub(r"=+\s*\S+\.(?:jpg|jpeg|png|webp)\s*=+", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    raw_chunks = re.split(
        r"(?<=[。，、；：！？\.?!,;:…])|(?<=[也矣焉哉乎耳而已])",
        text,
    )
    chunks = [c.strip() for c in raw_chunks if c.strip()]

    split_chunks: list[str] = []
    for chunk in chunks:
        if len(chunk) <= max_len:
            split_chunks.append(chunk)
        elif " " in chunk:
            words = chunk.split(" ")
            buf = ""
            for w in words:
                candidate = f"{buf} {w}".strip() if buf else w
                if len(candidate) <= max_len:
                    buf = candidate
                else:
                    connected = _keep_connected_tail(buf, w, max_len, 4) if buf else None
                    if connected is not None:
                        prefix, buf = connected
                        if prefix:
                            split_chunks.append(prefix)
                        continue
                    if buf:
                        split_chunks.append(buf)
                    buf = w
            if buf:
                split_chunks.append(buf)
        else:
            for i in range(0, len(chunk), target_len):
                split_chunks.append(chunk[i : i + target_len])

    segments: list[str] = []
    for item in split_chunks:
        if not segments:
            segments.append(item)
            continue
        prev = segments[-1]
        if (len(prev) < min_len or len(item) < min_len) and (len(prev) + len(item) + 1 <= max_len):
            sep = " " if (" " in prev or " " in item) else ""
            segments[-1] = f"{prev}{sep}{item}".strip()
        else:
            segments.append(item)

    if len(segments) >= 2 and len(segments[-1]) < min_len:
        last = segments.pop()
        prev = segments[-1]
        sep = " " if (" " in prev or " " in last) else ""
        if len(prev) + len(last) + len(sep) <= max_len + 4:
            segments[-1] = f"{prev}{sep}{last}".strip()
        else:
            segments.append(last)

    return segments
