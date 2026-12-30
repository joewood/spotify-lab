@echo off
cd /d "%~dp0"
uv run --locked python auto-list.py batch --group Holidays %*
