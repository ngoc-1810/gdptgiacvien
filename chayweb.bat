@echo off
cd /d D:\webgdpt
start "Server GDPT" cmd /k python server.py
timeout /t 3 >nul
start "Tunnel GDPT" cmd /k "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:8765