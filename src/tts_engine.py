import json
import time
from typing import List

class TTSEngine:
    def __init__(self, backend: str = "pyttsx3"):
        self.backend = backend
        self.engine = None
        self.initialization_error = None
        if backend == "pyttsx3":
            try:
                import pyttsx3
                self.engine = pyttsx3.init()
                self.engine.setProperty("rate", 170)
            except Exception as e:
                self.initialization_error = str(e)
                self.engine = None

    def set_rate(self, rate: int):
        if self.backend == "pyttsx3" and self.engine:
            try:
                self.engine.setProperty("rate", int(rate))
            except Exception:
                pass

    def stop(self):
        if self.backend == "pyttsx3" and self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass

    def speak(self, text: str):
        if self.backend != "pyttsx3" or not self.engine:
            raise RuntimeError(f"TTS 엔진을 사용할 수 없습니다: {self.initialization_error}")

        errors = []
        completion = []

        def on_finished(name, completed):
            completion.append(completed)

        error_token = self.engine.connect("error", lambda name, exception: errors.append(exception))
        finished_token = self.engine.connect("finished-utterance", on_finished)
        loop_started = False
        try:
            self.engine.startLoop(False)
            loop_started = True
            self.engine.iterate()
            if not errors:
                self.engine.say(text)
            while self.engine.isBusy() and not errors:
                self.engine.iterate()
                time.sleep(0.01)
            if errors:
                raise RuntimeError(f"TTS 재생 오류: {errors[0]}") from errors[0]
            if not completion or not completion[-1]:
                raise RuntimeError("TTS 구간이 끝까지 재생되지 않았습니다.")
        finally:
            if loop_started:
                self.engine.endLoop()
            self.engine.disconnect(error_token)
            self.engine.disconnect(finished_token)

    def play_segments(self, segments: List[str], pause_ms: int = 200):
        for seg in segments:
            self.speak(seg)
            if pause_ms > 0:
                time.sleep(pause_ms / 1000.0)

    @staticmethod
    def to_speech_json(segments: List[str], pause_ms: int = 200) -> str:
        payload = {
            "type": "speech",
            "segments": [{"text": s, "pause_ms": pause_ms} for s in segments]
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)
