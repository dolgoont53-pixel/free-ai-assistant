@echo off
setlocal
cd /d "%~dp0"
title Browser Lite
py -3 -B desktop.py %*
if errorlevel 1 pause
