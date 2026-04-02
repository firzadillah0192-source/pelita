@echo off
echo Starting PELITA...
echo Accessible from any IP on port 8001
echo Ensure your LLM Gateway is running at port 5000
python manage.py runserver 0.0.0.0:8001
pause
