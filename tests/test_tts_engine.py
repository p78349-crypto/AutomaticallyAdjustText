import sys
sys.path.append("src")
from tts_engine import TTSEngine

import unittest


class FakeSpeechEngine:
    def __init__(self, fail=False):
        self.callbacks = {}
        self.busy = False
        self.pending = False
        self.fail = fail
        self.spoken = []

    def connect(self, topic, callback):
        self.callbacks[topic] = callback
        return topic

    def disconnect(self, token):
        del self.callbacks[token]

    def startLoop(self, use_driver_loop):
        self.busy = True

    def say(self, text):
        self.spoken.append(text)
        self.busy = True
        self.pending = True

    def iterate(self):
        if self.pending:
            if self.fail:
                self.callbacks["error"](None, RuntimeError("장치 오류"))
            else:
                self.callbacks["finished-utterance"](None, True)
            self.pending = False
        self.busy = False

    def isBusy(self):
        return self.busy

    def endLoop(self):
        pass


class TestSpeechEngine(unittest.TestCase):
    def test_multiple_utterances_complete(self):
        tts = TTSEngine(backend="test")
        tts.backend = "pyttsx3"
        tts.engine = FakeSpeechEngine()
        for text in ("첫 번째", "두 번째", "세 번째"):
            tts.speak(text)
        self.assertEqual(tts.engine.spoken, ["첫 번째", "두 번째", "세 번째"])

    def test_speech_errors_are_not_reported_as_success(self):
        tts = TTSEngine(backend="test")
        with self.assertRaises(RuntimeError):
            tts.speak("내용")
        tts.backend = "pyttsx3"
        tts.engine = FakeSpeechEngine(fail=True)
        with self.assertRaisesRegex(RuntimeError, "장치 오류"):
            tts.speak("내용")

def test_to_speech_json():
    segs = ["안녕", "하세요"]
    j = TTSEngine.to_speech_json(segs)
    assert '"text": "안녕"' in j
    print("tts json ok")

if __name__ == "__main__":
    test_to_speech_json()
    unittest.main()
