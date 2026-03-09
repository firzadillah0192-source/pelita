import json
import re
import time
import logging
import traceback
from typing import List, Dict, Any
from django.conf import settings
from .models import Exam, ExamQuestion
from core.models import ContentSource
from openai import OpenAI

logger = logging.getLogger(__name__)


class ExamGenerator:
    """
    Service to generate exams from multiple sources using AI (Gemini via Proxy).
    """
    
    def __init__(self, exam: Exam):
        self.exam = exam
        self.client = OpenAI(
            api_key=getattr(settings, 'GEMINI_PROXY_KEY', 'sk-rahasia-project-charter'),
            base_url=getattr(settings, 'GEMINI_PROXY_URL', 'http://127.0.0.1:8317/v1'),
        )
        self.model = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
        self.max_retries = 3
        self.base_delay = 5  # seconds

    def generate(self, sources_config: List[Dict]):
        total_questions = self.exam.config.get('total_questions', 10)
        distribution = self.exam.config.get('distribution', {'multiple_choice': 50, 'true_false': 30, 'essay': 20})
        difficulty = self.exam.config.get('difficulty', 'medium')
        
        # Calculate target counts per type
        targets = {
            'multiple_choice': int(total_questions * (distribution['multiple_choice'] / 100)),
            'true_false': int(total_questions * (distribution['true_false'] / 100)),
            'essay': int(total_questions * (distribution['essay'] / 100))
        }
        
        # Adjust for rounding
        current_total = sum(targets.values())
        if current_total < total_questions:
            targets['multiple_choice'] += (total_questions - current_total)
            
        # Distribute targets across sources based on weight
        questions_to_create = []
        for src_conf in sources_config:
            source = ContentSource.objects.get(id=src_conf['source_id'])
            weight = src_conf.get('weight', 0)
            
            source_targets = {
                k: max(1, int(v * (weight / 100))) if v > 0 else 0 for k, v in targets.items()
            }
            questions_to_create.append({
                'source': source,
                'targets': source_targets
            })

        order_counter = 1
        for item in questions_to_create:
            for q_type, count in item['targets'].items():
                if count > 0:
                    content = item['source'].content_parsed or item['source'].content_raw or ''
                    questions_data = self._generate_questions_from_ai(
                        content,
                        count,
                        q_type,
                        difficulty,
                        item['source'].name
                    )
                    
                    for q_data in questions_data:
                        ExamQuestion.objects.create(
                            exam=self.exam,
                            text=q_data.get('text', q_data.get('question', '')),
                            question_type=q_data.get('type', q_type),
                            options=q_data.get('options', []),
                            correct_answer_text=q_data.get('correct_answer', q_data.get('explanation', '')),
                            points=q_data.get('points', 5 if q_type == 'essay' else 1),
                            order=order_counter
                        )
                        order_counter += 1
                
        # Update total points
        self.exam.total_points = sum(q.points for q in self.exam.questions.all())
        self.exam.save()

    def _generate_questions_from_ai(self, content: str, count: int, q_type: str, difficulty: str, source_name: str = '') -> List[Dict]:
        """
        Generate exam questions using AI (Gemini via OpenAI-compatible proxy).
        Falls back to mock data if AI call fails.
        """
        if not content or not content.strip():
            print(f"[ExamGenerator] WARNING: Empty content for source '{source_name}', using mock")
            return self._mock_ai_response(count, q_type, difficulty, source_name)
        
        # Truncate very long content
        if len(content) > 10000:
            content = content[:10000] + "..."

        difficulty_guide = {
            'easy': "Basic recall and simple understanding. Questions should be straightforward.",
            'medium': "Requires understanding and some application. Include some 'why' questions.",
            'hard': "Requires analysis, application, and deeper understanding. Include scenario-based questions."
        }

        type_instruction = ""
        if q_type == 'multiple_choice':
            type_instruction = """For each question provide exactly 4 options. Only ONE option should be correct.
Format each option as: {"text": "option text", "is_correct": true/false}"""
        elif q_type == 'true_false':
            type_instruction = """For each question provide exactly 2 options: True and False.
Format: [{"text": "True", "is_correct": true/false}, {"text": "False", "is_correct": true/false}]"""
        elif q_type == 'essay':
            type_instruction = """For essay questions, provide an expected answer or key points in the "correct_answer" field.
Set options to an empty array []."""

        prompt = f"""You are an expert educator creating exam questions based on learning material.

Generate exactly {count} {q_type.replace('_', ' ')} questions at {difficulty.upper()} difficulty level.
{difficulty_guide.get(difficulty, difficulty_guide['medium'])}

{type_instruction}

IMPORTANT RULES:
1. Questions MUST be based on the actual content provided below
2. Questions should test real understanding of the material
3. ALL questions and options MUST be written in English, even if the source content is in another language
4. DO NOT create generic/placeholder questions
5. Each question must be unique and test different concepts

LEARNING MATERIAL (Source: {source_name}):
{content}

Respond ONLY with a valid JSON array. Each object must have:
- "text": the question text
- "type": "{q_type}"  
- "options": array of option objects (for MC/TF) or empty array (for essay)
- "correct_answer": explanation or answer key
- "points": {5 if q_type == 'essay' else 1}

JSON array:"""

        try:
            # Retry loop for rate-limit errors
            result = None
            for attempt in range(self.max_retries + 1):
                try:
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are an expert exam creator. Always respond with valid JSON only. No markdown, no explanation, just the JSON array."
                            },
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                    )
                    result = response.choices[0].message.content.strip()
                    break  # Success, exit retry loop
                except Exception as retry_exc:
                    error_str = str(retry_exc)
                    is_rate_limit = '429' in error_str or 'RESOURCE_EXHAUSTED' in error_str
                    if is_rate_limit and attempt < self.max_retries:
                        delay = self.base_delay * (2 ** attempt)
                        logger.warning(
                            f"[ExamGenerator] Rate limited (attempt {attempt + 1}/{self.max_retries + 1}). "
                            f"Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                    else:
                        raise

            questions = self._parse_json_response(result)
            
            if not questions:
                print(f"[ExamGenerator] WARNING: AI returned no valid questions, falling back to mock")
                return self._mock_ai_response(count, q_type, difficulty, source_name)
            
            # Normalize the response format
            normalized = []
            for q in questions[:count]:
                normalized.append({
                    'text': q.get('text', q.get('question', '')),
                    'type': q_type,
                    'options': q.get('options', []),
                    'correct_answer': q.get('correct_answer', q.get('explanation', '')),
                    'points': q.get('points', 5 if q_type == 'essay' else 1)
                })
            
            return normalized
        
        except Exception as e:
            print(f"[ExamGenerator] ERROR calling AI: {e}")
            traceback.print_exc()
            return self._mock_ai_response(count, q_type, difficulty, source_name)

    def _parse_json_response(self, response: str) -> list:
        """Parse JSON from AI response, handling markdown code blocks"""
        response = response.strip()
        
        patterns = [
            r'```json\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
            r'\[[\s\S]*\]',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, response)
            if match:
                json_str = match.group(1) if match.lastindex else match.group(0)
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    continue
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            print(f"[ExamGenerator] Failed to parse JSON: {response[:500]}")
            return []

    def _mock_ai_response(self, count, q_type, difficulty, source_name=''):
        """Fallback mock data when AI is unavailable"""
        results = []
        label = f"from '{source_name}'" if source_name else "from source"
        
        for i in range(count):
            if q_type == 'multiple_choice':
                results.append({
                    'text': f'[MOCK-{difficulty.upper()}] Sample MC Question {i+1} {label}?',
                    'type': 'multiple_choice',
                    'options': [
                        {'text': 'Option A', 'is_correct': True},
                        {'text': 'Option B', 'is_correct': False},
                        {'text': 'Option C', 'is_correct': False},
                        {'text': 'Option D', 'is_correct': False},
                    ],
                    'correct_answer': 'Option A is the correct answer.',
                    'points': 1
                })
            elif q_type == 'true_false':
                results.append({
                    'text': f'[MOCK-{difficulty.upper()}] Sample TF Statement {i+1} {label}.',
                    'type': 'true_false',
                    'options': [
                        {'text': 'True', 'is_correct': True},
                        {'text': 'False', 'is_correct': False},
                    ],
                    'correct_answer': 'True. This is a mock question.',
                    'points': 1
                })
            elif q_type == 'essay':
                results.append({
                    'text': f'[MOCK-{difficulty.upper()}] Explain concept {i+1} {label} in detail.',
                    'type': 'essay',
                    'options': [],
                    'correct_answer': 'Expected answer key...',
                    'points': 5
                })
        return results
