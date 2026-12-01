@echo off
title Smart Attendance - Frontend
color 0B
echo.
echo ============================================================
echo   SMART ATTENDANCE SYSTEM - FRONTEND
echo ============================================================
echo.
echo Killing any stale process on port 5173...
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr ":5173 "') do (
    if not "%%a"=="0" taskkill /PID %%a /F >nul 2>&1
)
echo.
echo Starting Vite frontend...
cd /d "C:\Users\Sharath\Downloads\smart-attendance_1\smart-attendance\frontend"
node node_modules\vite\bin\vite.js --host 0.0.0.0 --port 5173
