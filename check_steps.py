import os
import django
import sys

# Setup Django Environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import ChatFlowStep

print(f"Total Steps: {ChatFlowStep.objects.count()}")
for s in ChatFlowStep.objects.all():
    print(f"ID: {s.id}, Title: {s.title}, Start: {s.is_start}")
