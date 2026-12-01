@echo off
title Smart Attendance - Backend
color 0A
echo.
echo ============================================================
echo   SMART ATTENDANCE SYSTEM - BACKEND
echo ============================================================
echo.
echo Killing any stale process on port 8000...
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr ":8000 "') do (
    if not "%%a"=="0" taskkill /PID %%a /F >nul 2>&1
)
echo.
echo Starting FastAPI backend...
cd /d "C:\Users\Sharath\Downloads\smart-attendance_1\smart-attendance\backend"
C:\Python314\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
