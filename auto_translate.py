import os
import glob
import re

def do_replacement():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(base_dir, 'templates')
    
    dict_map = {
        "Generate from": "Buat dari",
        "New Deck Name": "Nama Dek Baru",
        "Number of Cards": "Jumlah Kartu",
        "Recommended: 10-15 cards per generation for best quality using Gemini.": "Disarankan: 10-15 kartu per generasi untuk kualitas terbaik menggunakan Gemini.",
        "AI will analyze the content and generate Q&A pairs suitable for spaced repetition.": "AI akan menganalisis konten dan menghasilkan pasangan Tanya-Jawab yang cocok untuk pengulangan berjarak.",
        "Generate Cards": "Buat Kartu",
        "Generating...": "Sedang membuat...",
        "Quiz Title": "Judul Kuis",
        "Select Source Material": "Pilih Sumber Materi",
        "-- Choose a source --": "-- Pilih sumber --",
        "e.g. Fundamental Network Quiz": "msl. Kuis Fundamental Jaringan",
        "Easy (Basic Recall)": "Mudah (Mengingat Dasar)",
        "Medium (Understanding)": "Sedang (Pemahaman)",
        "Hard (Application)": "Sulit (Penerapan)",
        "True / False": "Benar / Salah",
        "Select Question Types": "Pilih Tipe Pertanyaan",
        "Generate Now": "Buat Sekarang"
    }

    files_to_process = []
    for ext in ('**/*.html',):
        files_to_process.extend(glob.glob(os.path.join(templates_dir, ext), recursive=True))

    for filepath in files_to_process:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        new_content = content
        
        for eng, ind in dict_map.items():
            pattern = re.compile(r'(>[\s]*)(' + re.escape(eng) + r')([\s]*<)')
            def replacer(match):
                return f"{match.group(1)}{{% if user.profile.language_preference == 'en' %}}{eng}{{% else %}}{ind}{{% endif %}}{match.group(3)}"
            new_content = pattern.sub(replacer, new_content)

        # Handle the one inside javascript for Generating...
        if "Generating..." in new_content:
            new_content = new_content.replace(
                "Generating...", 
                "{% if user.profile.language_preference == 'en' %}Generating...{% else %}Sedang Memproses...{% endif %}"
            )

        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Updated whitespace wrapped: {os.path.relpath(filepath, templates_dir)}")

if __name__ == '__main__':
    do_replacement()
