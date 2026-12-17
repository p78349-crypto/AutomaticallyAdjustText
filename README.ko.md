# AutomaticallyAdjustText v0.3

AI 음성(TTS) 생성 시 자연스러운 어감과 호흡으로 읽히도록 원고·대본 문장을 자동 조절하고, 속도/휴지(`ms`)를 맞춰 즉시 TTS 미리듣기까지 할 수 있는 경량 Python GUI 도구입니다.

## 주요 기능

- **자연스러운 문장·호흡 자동 조절**: 긴 원고를 AI 음성이 읽기 좋은 길이와 단위로 실시간 정렬합니다.
- **TTS 미리보기 & 속도/휴지 조절**: 속도(`80~300`), 문장 간 휴지(`ms`)를 조절하며 구간별 TTS 재생 및 정지를 지원합니다.
- **출처 관리 & 프로젝트/JSON 내보내기**: 출처 번호 자동 삽입, `.pdhproj` 저장·불러오기, 조절된 `.txt` 저장 및 음성용 JSON 내보내기를 지원합니다.
- **15개국어 & 5종 테마 & 라운드 UI**: 상단 메뉴에서 15개 언어와 5종 테마(다크 · 노드 오로라 · 웜 차콜 · 세피아 · 라이트)를 즉시 전환하며 `settings.json`에 자동 저장됩니다.

## Windows 단독 실행

[Releases](https://github.com/p78349-crypto/AutomaticallyAdjustText/releases)에서 `AutomaticallyAdjustText.exe`를 내려받아 바로 실행하세요. Python이나 별도 패키지 설치가 필요 없습니다.
설정(`settings.json`)은 실행 파일 옆에 저장되므로 쓰기 권한이 있는 폴더에서 실행하세요.

## 소스 코드로 실행

```bash
pip install -r requirements.txt
python -m src.ui_app
```

Windows에서는 `run_app_hidden.vbs`(콘솔 창 없음) 또는 `run_app.bat`으로 바로 실행할 수 있습니다.
단독 EXE를 직접 빌드하려면 PyInstaller를 설치한 뒤 `powershell -File packaging_aat\build.ps1`을 실행하세요.

## 라이선스

CC BY-NC-SA 4.0 라이선스에 따라 배포됩니다. 개인 및 연구용으로는 무료이며, 상업적 활용 및 독점적 재배포는 금지됩니다.
