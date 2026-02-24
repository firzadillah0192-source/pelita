@echo off
echo Starting PELITA...
echo Ensure your Gemini Proxy is running at port 8317
start http://127.0.0.1:8001
python manage.py runserver 8001
pause
pause
