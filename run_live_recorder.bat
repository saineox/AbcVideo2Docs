@echo off
REM Launch Live Recorder Application
echo Starting Live Recorder...
cd /d "%~dp0"
python -m streamlit run live_recorder/live_recorder_app.py --server.port 8501
pause
