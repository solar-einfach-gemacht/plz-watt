@echo off
title RegioStrom – Lokales Energie-Dashboard
echo Starte RegioStrom auf http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
pause