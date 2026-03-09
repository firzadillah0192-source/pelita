"""
AI Generator for PELITA
Uses Gemini (via CLI Proxy) to generate flashcards and quiz questions
"""
import json
import re
import time
import logging
from openai import OpenAI
from django.conf import settings

logger = logging.getLogger(__name__)


class AIGenerator:
    """
    AI-powered content generator using Gemini via CLI Proxy
    """
    
    def __init__(self):
        self.client = OpenAI(
            api_key=getattr(settings, 'GEMINI_PROXY_KEY', 'sk-rahasia-project-charter'),
            base_url=getattr(settings, 'GEMINI_PROXY_URL', 'http://127.0.0.1:8317/v1'),
        )
        self.model = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
        self.max_retries = 3
        self.base_delay = 5  # seconds
    
    def generate_flashcards(self, content: str, num_cards: int = 10, language: str = 'Indonesian') -> list:
        """
        Generate flashcards from content
        """
        if not content or not content.strip():
            raise ValueError("Content is empty")
        
        prompt = f"""You are an expert educator creating flashcards for effective learning.

Based on the following learning material, create exactly {num_cards} flashcards.

Rules:
1. Each flashcard should test ONE specific concept
2. Front: Clear, concise question or term
3. Back: Direct answer with key details
4. Cover the most important concepts
5. Use simple, clear language
6. Vary question types (definition, concept, application)
7. The output items MUST be in the following language: {language.upper()}

LEARNING MATERIAL:
{content[:8000]}

Respond ONLY with a valid JSON array in this exact format:
[
  {{"front": "question or term here", "back": "answer or definition here"}},
  ...
]

Generate exactly {num_cards} flashcards as a JSON array:"""

        try:
            result = self._call_with_retry(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert educator. Always respond with valid JSON only."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
            )
            
            # Parse JSON from response
            cards = self._parse_json_response(result)
            
            if not cards:
                raise ValueError("No valid flashcards generated")
            
            return cards[:num_cards]
        
        except Exception as e:
            print(f"Error generating flashcards: {e}")
            raise
    
    def generate_quiz(
        self,
        content: str,
        num_questions: int = 10,
        difficulty: str = 'medium',
        question_types: list = None,
        language: str = 'Indonesian'
    ) -> list:
        """
        Generate quiz questions from content
        
        Args:
            content: The learning material text
            num_questions: Number of questions to generate
            difficulty: 'easy', 'medium', or 'hard'
            question_types: List of types ['multiple_choice', 'true_false', 'fill_blank']
            language: Language of the output questions
        
        Returns:
            List of question dicts
        """
        if question_types is None:
            question_types = ['multiple_choice']
        
        types_str = ', '.join(question_types)
        
        difficulty_guide = {
            'easy': "Basic recall and simple understanding. Questions should be straightforward.",
            'medium': "Requires understanding and some application. Include some 'why' questions.",
            'hard': "Requires analysis, application, and deeper understanding. Include scenario-based questions."
        }
        
        prompt = f"""You are an expert educator creating quiz questions for assessment.

Based on the following learning material, create exactly {num_questions} quiz questions.

DIFFICULTY LEVEL: {difficulty.upper()}
{difficulty_guide.get(difficulty, difficulty_guide['medium'])}

QUESTION TYPES TO USE: {types_str}

RULES:
1. Cover important concepts from the material
2. For multiple_choice: 4 options, exactly 1 correct
3. For true_false: Statement with clear true/false answer
4. For fill_blank: Sentence with ONE blank, answer is a single word/phrase
5. Include brief explanation for each answer
6. Include brief analysis ("analysis") on why this answer is correct or why the concept it tests is important.
7. Include a "reference_url" if the material implies a specific learning link or documentation. Otherwise, leave it empty or provide a very general reputable search URL for the topic.
8. If the material contains markdown images (e.g. `![Image](https://...)`), ONLY include the URL in the "image_url" field if the image's immediate surrounding text EXACTLY matches the specific topic of the question. DO NOT mix up images from different sections (e.g. do not put an Administrator dashboard image on a License dashboard question). If unsure, leave it empty.
9. Vary the topics covered
10. The output items (question, options, explanation, analysis, reference_url, image_url) MUST be in the following language: {language.upper()}

LEARNING MATERIAL:
{content[:8000]}

Respond ONLY with a valid JSON array in this exact format:
[
  {{
    "type": "multiple_choice",
    "question": "What is X?",
    "options": [
      {{"text": "Option A", "is_correct": false}},
      {{"text": "Option B", "is_correct": true}},
      {{"text": "Option C", "is_correct": false}},
      {{"text": "Option D", "is_correct": false}}
    ],
    "explanation": "Brief explanation of the correct answer",
    "analysis": "Short analysis of why this answer is correct or important",
    "reference_url": "https://example.com/docs/x",
    "image_url": "https://example.com/image.png"
  }},
  {{
    "type": "true_false",
    "question": "Statement that is true or false",
    "options": [
      {{"text": "True", "is_correct": true}},
      {{"text": "False", "is_correct": false}}
    ],
    "explanation": "Why this is true/false",
    "analysis": "Short analysis of why this answer is correct or important",
    "reference_url": "",
    "image_url": ""
  }},
  {{
    "type": "fill_blank",
    "question": "The capital of Indonesia is ___.",
    "options": [
      {{"text": "Jakarta", "is_correct": true}}
    ],
    "explanation": "Brief explanation",
    "analysis": "Short analysis of why this answer is correct or important",
    "reference_url": "",
    "image_url": ""
  }}
]

Generate exactly {num_questions} questions as a JSON array:"""

        try:
            result = self._call_with_retry(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert educator. Always respond with valid JSON only."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
            )
            
            # Parse JSON from response
            questions = self._parse_json_response(result)
            
            if not questions:
                raise ValueError("No valid questions generated")
            
            return questions[:num_questions]
        
        except Exception as e:
            print(f"Error generating quiz: {e}")
            raise
    
    def _call_with_retry(self, messages: list, temperature: float = 0.7) -> str:
        """
        Call the AI API with automatic retry and exponential backoff for 429 errors.
        Returns the raw text content from the AI response.
        """
        last_exception = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                last_exception = e
                error_str = str(e)
                # Check if it's a 429 rate-limit / capacity error
                is_rate_limit = '429' in error_str or 'RESOURCE_EXHAUSTED' in error_str
                if is_rate_limit and attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)  # 5s, 10s, 20s
                    logger.warning(
                        f"AI API rate limited (attempt {attempt + 1}/{self.max_retries + 1}). "
                        f"Retrying in {delay}s..."
                    )
                    time.sleep(delay)
                else:
                    raise
        # Should not reach here, but just in case
        raise last_exception

    def _parse_json_response(self, response: str) -> list:
        """
        Parse JSON from AI response, handling markdown code blocks
        """
        # Remove markdown code blocks if present
        response = response.strip()
        
        # Try to find JSON array in the response
        patterns = [
            r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
            r'```\s*([\s\S]*?)\s*```',       # ``` ... ```
            r'\[[\s\S]*\]',                   # Direct JSON array
        ]
        
        for pattern in patterns:
            match = re.search(pattern, response)
            if match:
                json_str = match.group(1) if match.lastindex else match.group(0)
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    continue
        
        # Last resort: try parsing the whole response
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            print(f"Failed to parse JSON from response: {response[:500]}")
            return []
