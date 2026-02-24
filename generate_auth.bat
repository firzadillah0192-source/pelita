@echo off
echo Starting Auth Flow...
cd proxy
cli-proxy-api.exe -login
echo.
echo Auth file generated successfully!
pause
