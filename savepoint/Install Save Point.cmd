@echo off
rem Puts Save Point on your desktop and in your start menu, and starts it with Windows. Double-click it once.
title Install Save Point
cd /d "%~dp0"
where node >nul 2>nul || (echo Save Point needs Node.js. Get it from https://nodejs.org, then double-click this again. & pause & exit /b 1)
node -e "require('node:sqlite')" >nul 2>nul || (echo Your Node.js is too old. Get the newest one from https://nodejs.org, then double-click this again. & pause & exit /b 1)
node --no-warnings desktop.mjs --install || pause
