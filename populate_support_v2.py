import os
import django
import sys

# Setup Django Environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import ChatFlowStep, ChatFlowOption

def update_flow():
    # Clear existing to start fresh and avoid duplicates/messy links
    ChatFlowOption.objects.all().delete()
    ChatFlowStep.objects.all().delete()

    # 1. Welcome Menu
    n_start = ChatFlowStep.objects.create(
        title="Welcome Menu",
        bot_message="Halo! Selamat datang di Pusat Bantuan PELITA. Silakan pilih topik bantuan di bawah ini:",
        is_start=True
    )

    # 2. Cara Bermain
    n_how_to = ChatFlowStep.objects.create(
        title="Cara Bermain",
        bot_message="**Cara Bermain PELITA:**\n\n1. **Tambah Sumber:** Masukkan URL Notion, PDF, atau teks di menu 'Sumber Belajarku'.\n2. **Gunakan AI:** Klik 'Generate' pada sumber untuk membuat Flashcard atau Kuis otomatis.\n3. **Belajar:** Review Flashcard setiap hari menggunakan sistem Repitisi Berjarak (SRS).\n4. **Kuis:** Uji pemahamanmu dengan kuis interaktif dan dapatkan skor tinggi untuk naik level!"
    )

    # 3. Aturan Bermain
    n_rules = ChatFlowStep.objects.create(
        title="Aturan Bermain",
        bot_message="**Aturan Bermain & Progres:**\n\n1. **Daily Streak:** Belajar minimal 1x setiap hari untuk menjaga streak tetap menyala.\n2. **EXP & Level:** Selesaikan kuis dan ujian untuk mengumpulkan EXP.\n3. **Ujian (Exams):** Ujian resmi harus dikerjakan dalam batas waktu tertentu dan akan dinilai oleh Evaluator.\n4. **Role:** Administrator mengelola sistem, Reviewer membimbing siswa, dan Student fokus belajar."
    )

    # 4. Setup Gatcha
    n_gatcha_setup = ChatFlowStep.objects.create(
        title="Setup Gatcha",
        bot_message="**Cara Setup Gatcha / Spin Wheel:**\n\n1. **Persiapan:** Pastikan fitur Gatcha telah diaktifkan oleh Admin di dashboard utama.\n2. **Tiket:** User harus memiliki 'Spin Ticket' yang bisa didapat dari login harian atau menyelesaikan kuis.\n3. **Kustomisasi:** Masuk ke menu Admin > Chatbot Builder jika ingin mengubah pesan/hadiah interaktif.\n4. **Running:** Klik tombol 'SPIN' pada widget yang tersedia untuk memulai undian hadiah."
    )

    # 5. Rekomendasi Gatcha
    n_gatcha_tips = ChatFlowStep.objects.create(
        title="Rekomendasi Gatcha",
        bot_message="**Tips Membuat Gatcha Menarik:**\n\n1. **Hadiah Bervariasi:** Campurkan hadiah kecil (poin) dengan hadiah besar (pembukaan materi eksklusif).\n2. **Visualisasi:** Pastikan animasi wheel/spin mulus untuk memberikan sensasi 'gaming'.\n3. **Limited Offer:** Buat event gatcha terbatas (Misal: Event Ramadhan) dengan hadiah spesial.\n4. **Progressive Luck:** Meningkatkan peluang menang hadiah besar setiap kali user gagal (Pity System)."
    )

    # 6. Admin Form
    n_admin = ChatFlowStep.objects.create(
        title="Form Hubungi Admin",
        bot_message="Silakan lengkapi formulir di bawah ini dengan menyertakan Nomor Telepon dan detail kendala Anda. Kami akan segera merespon.",
        is_form=True,
        form_fields=[
            {"name": "phone", "label": "No. Telepon", "type": "tel", "required": True, "placeholder": "08123456..."},
            {"name": "issue", "label": "Detail Kendala", "type": "textarea", "required": True, "placeholder": "Jelaskan kendala Anda di sini..."}
        ]
    )

    # Create Options for Start Menu
    ChatFlowOption.objects.create(step=n_start, label="📖 Cara Bermain (Guide)", next_step=n_how_to)
    ChatFlowOption.objects.create(step=n_start, label="⚖️ Aturan Bermain (Rules)", next_step=n_rules)
    ChatFlowOption.objects.create(step=n_start, label="🎰 Setup Gatcha & Wheel", next_step=n_gatcha_setup)
    ChatFlowOption.objects.create(step=n_start, label="💡 Rekomendasi Gatcha", next_step=n_gatcha_tips)
    ChatFlowOption.objects.create(step=n_start, label="👨‍💻 Hubungi Admin", next_step=n_admin)

    # Add "Back to Main" buttons for each info step
    for step in [n_how_to, n_rules, n_gatcha_setup, n_gatcha_tips]:
        ChatFlowOption.objects.create(step=step, label="🔙 Kembali ke Menu Utama", next_step=n_start)

    print("Success: Chat flow has been updated with detailed instructions.")

if __name__ == '__main__':
    update_flow()
