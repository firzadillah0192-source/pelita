import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from integrations.ai_generator import AIGenerator

def run_test():
    gen = AIGenerator()
    print("Testing generate_flashcards...")
    content = "The mitochondria is the powerhouse of the cell."
    
    try:
        cards = gen.generate_flashcards(content, num_cards=1, language="English")
        print("\nSUCCESS! Generated cards:")
        print(cards)
    except Exception as e:
        print("\nERROR testing flashcards:")
        print(e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_test()
