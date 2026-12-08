@echo off
title Piano LAN Server
cd /d "%~dp0"

set PORT=8000

echo ========================================================
echo          Piano Score App - LAN HTTP Server
echo ========================================================
echo.
echo [Local URL]
echo   http://localhost:%PORT%/index.html
echo.
echo [LAN URLs - Phone / Tablet / Other PC]
python -c "import socket; ips=sorted({i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not i[4][0].startswith(('127.','169.254.'))}); [print('  http://%s:%s/index.html' % (ip, '%PORT%')) for ip in ips]"
echo.
echo Keep this window open. Press Ctrl+C to stop.
echo ========================================================
echo.

python -m http.server %PORT% --bind 0.0.0.0

echo.
pause
