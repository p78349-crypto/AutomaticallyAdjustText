@echo off
REM AutomaticallyAdjustText 실행 스크립트
REM Python 환경에서 src/ui_app.py를 실행합니다.

setlocal
cd /d "%~dp0"

REM 가상환경이 있으면 활성화 (선택)
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

REM requirements 설치 확인
call python -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    set "result=1"
    goto finish
)

REM 앱 실행
call python -m src.ui_app
set "result=%errorlevel%"

:finish
if /I not "%~1"=="--no-console" pause
exit /b %result%
