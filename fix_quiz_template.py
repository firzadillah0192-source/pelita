
import os

content = """{% extends 'base.html' %}

{% block page_title %}Taking Quiz: {{ quiz.title }}{% endblock %}

{% block content %}
<div class="quiz-container">

    <!-- Progress Bar -->
    <div style="margin-bottom: var(--space-xl);">
        <div style="display: flex; justify-content: space-between; margin-bottom: var(--space-xs); font-size: 0.9rem; color: var(--text-secondary);">
            <span id="q-progress">Question 1 of {{ questions|length }}</span>
            <span id="timer">00:00</span>
        </div>
        <div class="progress-bar">
            <div class="progress-fill" id="progress-fill" style="width: 0%;"></div>
        </div>
    </div>

    <form id="quiz-form" onsubmit="submitQuiz(event)">

        {% for question in questions %}
        <div class="quiz-question" id="q-{{ question.pk }}" {% if not forloop.first %}style="display: none;"{% endif %}>
            <div class="quiz-question-text">
                {{ forloop.counter }}. {{ question.question_text }}
            </div>

            <div class="quiz-options">
                {% if question.question_type == 'fill_blank' %}
                <input type="text" id="answer-{{ question.pk }}" class="form-input" placeholder="Type your answer here..." autocomplete="off">
                {% else %}
                <input type="hidden" id="answer-{{ question.pk }}">
                {% for option in question.options.all %}
                <div class="quiz-option" onclick="selectOption(this, {{ question.pk }})" data-value="{{ option.pk }}">
                    {{ option.text }}
                </div>
                {% endfor %}
                {% endif %}
            </div>

            <div style="display: flex; justify-content: space-between; margin-top: var(--space-xl);">
                {% if not forloop.first %}
                <button type="button" class="btn btn-secondary" onclick="prevQuestion({{ forloop.counter0 }})">Previous</button>
                {% else %}
                <div></div>
                {% endif %}

                {% if not forloop.last %}
                <button type="button" class="btn btn-primary" onclick="nextQuestion({{ forloop.counter0 }})">Next</button>
                {% else %}
                <button type="submit" class="btn btn-primary">Submit Quiz</button>
                {% endif %}
            </div>
        </div>
        {% endfor %}

    </form>

</div>

{% endblock %}

{% block extra_js %}
<script>
    const questions = [{% for q in questions %}{{ q.pk }}{% if not forloop.last %}, {% endif %}{% endfor %}];
    let currentIdx = 0;

    // Timer
    let startTime = Date.now();
    setInterval(() => {
        const seconds = Math.floor((Date.now() - startTime) / 1000);
        const mins = Math.floor(seconds / 60).toString().padStart(2, '0');
        const secs = (seconds % 60).toString().padStart(2, '0');
        document.getElementById('timer').textContent = `${mins}:${secs}`;
    }, 1000);

    function showQuestion(idx) {
        document.querySelectorAll('.quiz-question').forEach(el => el.style.display = 'none');
        document.getElementById(`q-${questions[idx]}`).style.display = 'block';

        document.getElementById('q-progress').textContent = `Question ${idx + 1} of ${questions.length}`;
        const percent = ((idx + 1) / questions.length) * 100;
        document.getElementById('progress-fill').style.width = `${percent}%`;

        currentIdx = idx;
    }

    window.nextQuestion = function(idx) {
        if (idx < questions.length - 1) {
            showQuestion(idx + 1);
        }
    };

    window.prevQuestion = function(idx) {
        if (idx > 0) {
            showQuestion(idx - 1);
        }
    };

    window.submitQuiz = async function(e) {
        e.preventDefault();

        if (!confirm('Submit your answers?')) return;

        const answers = {};

        questions.forEach(qId => {
            const input = document.getElementById(`answer-${qId}`);
            if (input.type === 'text') {
                answers[qId] = { text: input.value };
            } else {
                answers[qId] = { option_id: input.value };
            }
        });

        try {
            const btn = document.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = 'Submitting...';

            const result = await apiRequest("{% url 'quiz:submit' attempt.pk %}", 'POST', {
                answers: answers
            });

            if (result.success) {
                window.location.href = result.redirect_url;
            } else {
                alert('Error submitting quiz');
                btn.disabled = false;
            }

        } catch (error) {
            console.error(error);
            alert('Failed to submit quiz');
        }
    };

    // Init
    if (questions.length > 0) {
        showQuestion(0);
    }
</script>
{% endblock %}
"""

file_path = r"C:\Users\maheza.firzadillah\.gemini\antigravity\scratch\pelita\templates\quiz\quiz_take.html"

# Write directly with UTF-8 encoding
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"Successfully wrote {len(content)} bytes to {file_path}")
