import os
import django
import sys

# Setup Django Environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import ChatFlowStep, ChatFlowOption

def create_initial_flow():
    if ChatFlowStep.objects.exists():
        print("Chat flow already exists. Skipping initialization.")
        return

    # Node 1: Welcome
    n_start = ChatFlowStep.objects.create(
        title="Welcome Menu",
        bot_message="Halo! Ada yang bisa kami bantu hari ini? / Hello! How can we help you today?",
        is_start=True
    )

    # Node 2: FAQ Exam
    n_faq_exam = ChatFlowStep.objects.create(
        title="FAQ - Exams",
        bot_message="Untuk masalah ujian, pastikan Anda telah ditugaskan dari tab 'Siswa-ku' oleh Evaluator Anda. Jika waktunya habis, Anda tidak dapat melanjutkan."
    )

    # Node 3: FAQ Flashcards
    n_faq_flash = ChatFlowStep.objects.create(
        title="FAQ - Flashcards",
        bot_message="Flashcard yang dihasilkan AI membutuhkan sumber teks. Silakan menuju 'Sumber Belajarku' dan tambahkan URL atau PDF sebelum membuat Dek."
    )

    # Node 4: Chat Admin Form
    n_chat_admin = ChatFlowStep.objects.create(
        title="Chat Admin Form",
        bot_message="Silakan lengkapi formulir di bawah ini dengan menyertakan Nomor Telepon dan Isu/Kendala Anda. Kami akan merespon melalui Dashboard ini atau email Anda.",
        is_form=True
    )

    # Set Options
    ChatFlowOption.objects.create(step=n_start, label="Masalah Ujian / Exam Issues", next_step=n_faq_exam)
    ChatFlowOption.objects.create(step=n_start, label="Tutorial Flashcard", next_step=n_faq_flash)
    ChatFlowOption.objects.create(step=n_start, label="Hubungi Admin / Contact Admin", next_step=n_chat_admin)

    # Back links
    ChatFlowOption.objects.create(step=n_faq_exam, label="Kembali ke Menu Utama", next_step=n_start)
    ChatFlowOption.objects.create(step=n_faq_flash, label="Kembali ke Menu Utama", next_step=n_start)
    ChatFlowOption.objects.create(step=n_faq_exam, label="Masalah Lain / Hubungi Admin", next_step=n_chat_admin)

    print("Initial Support Chat Flow created successfully.")

if __name__ == '__main__':
    create_initial_flow()
