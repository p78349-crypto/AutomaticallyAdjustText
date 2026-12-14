import re
import requests

LOCAL_LLM_URL = "http://localhost:1234/v1/chat/completions"
MODEL_NAME = "local-model"

SYSTEM_PROMPT = """당신은 한문·고문 및 다국어 리딩북의 구문·어순 배열 도우미입니다.
선택된 구절을 자연스럽게 읽고 이해할 수 있도록 다음 순서로 정리하세요.

1. 의미 단위로 끊은 읽기 배열(원문 유지)
2. 어순 및 주요 허사·문법 기능 설명
3. 자연스러운 한국어 풀이

불필요한 서론은 줄이고 간결하게 작성하세요."""

def is_llm_available(timeout: float = 1.5) -> bool:
    try:
        r = requests.get("http://localhost:1234/v1/models", timeout=timeout)
        return r.status_code == 200
    except requests.RequestException:
        return False

def split_classical_clause(phrase: str) -> list[str]:
    cleaned = re.sub(r"\s+", "", phrase.strip())
    if not cleaned:
        return []
    parts = re.split(r"(?<=[。，、；：！？\.?!])|(?<=[也矣焉哉乎耳而已])", cleaned)
    return [p for p in parts if p]

def build_phrase_breakdown(phrase: str, reading: str = "", char_gloss: str = "", translation: str = "", use_llm: bool = True) -> dict:
    clauses = split_classical_clause(phrase)
    result = {
        "phrase": phrase,
        "clauses": clauses,
        "reading": reading,
        "char_gloss": char_gloss,
        "translation": translation,
        "grammar_guide": "",
    }

    if use_llm and is_llm_available():
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"대상 구절: {phrase}\n1차 참고 번역: {translation}"},
            ],
            "temperature": 0.2,
        }
        try:
            resp = requests.post(LOCAL_LLM_URL, json=payload, timeout=30)
            resp.raise_for_status()
            result["grammar_guide"] = resp.json()["choices"][0]["message"]["content"].strip()
        except requests.RequestException:
            result["grammar_guide"] = "로컬 LLM 응답을 가져오지 못해 기본 풀이만 표시합니다."
    else:
        result["grammar_guide"] = (
            "상세 훈음과 번역 방법(어순·허사·구문 풀이)을 보려면 "
            "로컬 LLM을 실행한 뒤 다시 선택해 주세요."
        )
    return result
