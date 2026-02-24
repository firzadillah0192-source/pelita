# 🎓 PELITA

### AI-Powered Personal E-Learning Intelligent Teaching Assistant

**Code style:** black | **Framework:** Django 6.0+

**PELITA** is an advanced AI-driven learning platform designed to enhance your study efficiency through intelligent content generation, spaced repetition, and seamless integration with Notion. It combines powerful LLMs (Gemini, OpenAI) with proven learning methodologies to deliver a personalized educational experience.

[Features](#-features) • [Installation](#-installation) • [Quick Start](#-quick-start) • [Configuration](#-configuration) • [Contributing](#-contributing)

---

> [!NOTE]
> **Educational Purpose**: PELITA is designed to assist in personal learning and knowledge retention. Ensure you have the necessary API keys and permissions for the integrated services.

## ✨ Features

### 🤖 AI-Powered Intelligence
*   **Multi-Provider Support**: Integrated with Google Gemini (via Proxy) and OpenAI for content generation.
*   **Intelligent Assistant**: Context-aware AI to help explain concepts, generate quizzes, and provide feedback.
*   **Automated Content Creation**: Generate flashcards and quiz questions automatically from your study materials.

### 🧠 Advanced Learning Tools
*   **Spaced Repetition System (SRS)**: Optimized algorithms to schedule reviews at the perfect time for maximum retention.
*   **Dynamic Flashcards**: Create, manage, and review flashcards with rich text support.
*   **Interactive Quizzes**: Test your knowledge with AI-generated quizzes and instant feedback.
*   **Exam Simulation**: Comprehensive exam modes to prepare for real-world tests.

### 🔌 Seamless Integration
*   **Notion Sync**: Import pages and databases directly from Notion to convert notes into study materials.
*   **Smart Parsing**: Intelligently extracts key concepts and definitions from your connected documents.

## 📋 Prerequisites

### Required
*   **Python 3.11** or higher
*   **API Keys**:
    *   Google Gemini API Key (or Proxy setup)
    *   OpenAI API Key (optional)
    *   Notion Integration Token (for Notion features)
    *   **Publicly Accessible Links**: For non-Notion sources (e.g., SharePoint, Google Docs), ensure links are set to "Public" or "Anyone with the link" so PELITA can access them.
    *   **Supported content types**:
        *   **Notion**: Direct integration via API.
        *   **Web Pages**: Any public article or documentation (HTML).
        *   **Text/Markdown**: You can manually copy-paste text from PDFs or Word docs.
        *   *Note: Direct PDF or Word file upload is not currently supported.*

## 🚀 Installation

### Step 1: Clone Repository
```bash
git clone https://github.com/yourusername/pelita.git
cd pelita
```

### Step 2: Set Up Python Environment
**Windows:**
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Configure Environment
Create a `.env` file in the root directory based on `.env.example`:

```ini
# .env configuration
SECRET_KEY=your-secret-key
DEBUG=True

# AI Configuration
GEMINI_PROXY_URL=http://127.0.0.1:8317/v1
GEMINI_PROXY_KEY=your-gemini-key
GEMINI_MODEL=gemini-2.5-flash

# Notion Integration
NOTION_API_KEY=your-notion-token
```

### Step 4: Initialize Database
```bash
python manage.py migrate
```

## 🎯 Quick Start

### Start the Application
**Option 1: Using the Batch Script (Windows)**
Simply run the provided startup script:
```cmd
run_pelita.bat
```
*Note: Ensure your Gemini Proxy is running on port 8317 if required.*

**Option 2: Manual Start**
```bash
python manage.py runserver 8001
```

Access the application at: `http://127.0.0.1:8001`

## 🔧 Configuration Reference

### PELITA Custom Settings
You can fine-tune the application in `config/settings.py` or `.env`:

```python
# Spaced Repetition Settings
SRS_DEFAULT_EASE = 2.5       # Default ease factor
SRS_INTERVAL_MODIFIER = 1.0  # Interval multiplier
SRS_NEW_CARDS_PER_DAY = 20   # New cards per day limit

# AI Settings
GEMINI_MODEL = 'gemini-2.5-flash'
```

## 🏗️ Project Structure

```
pelita/
├── config/                # Project configuration
├── core/                  # Core functionality & dashboard
├── flashcards/            # Flashcard management & SRS logic
├── quiz/                  # Quiz generation & handling
├── exams/                 # Exam simulation module
├── templates/             # HTML templates
├── static/                # CSS, JS, and images
├── manage.py              # Django management script
└── requirements.txt       # Project dependencies
```

## 🤝 Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

1.  Fork the repository
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

## 📄 License
This project is for personal and educational use.
