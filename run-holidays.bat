@echo off
cd /d "%~dp0"
uv run --locked spotify-lab batch --group Holidays %*
