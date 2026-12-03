@echo off
rem YouTube Downloader - GUI launcher
rem Double-click this file to open the downloader window normally
rem (with full access to write to any folder, e.g. Desktop).

cd /d "%~dp0"
python youtube_gui.py

if errorlevel 1 (
    echo.
    echo [ERROR] Something went wrong. Check the message above.
    pause
)
