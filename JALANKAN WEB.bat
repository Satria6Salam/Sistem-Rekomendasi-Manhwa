@echo off
setlocal
set "HTML=%~dp0\1_Program\Sistem Rekomendasi Manhwa.html"

if not exist "%HTML%" (
    echo File aplikasi tidak ditemukan:
    echo "%HTML%"
    pause
    exit /b 1
)

start "" "%HTML%"
