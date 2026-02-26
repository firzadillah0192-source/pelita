@echo off
echo Starting PELITA...
echo Accessible from any IP on port 8001
echo Ensure your Gemini Proxy is running at port 8317
python manage.py runserver 0.0.0.0:8001
pause
