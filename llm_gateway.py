import os
import sys
import requests
from flask import Flask, request, jsonify

from dotenv import load_dotenv

load_dotenv()

# ======================
# CONFIG
# ======================
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "https://ollama.zafirz.my.id/api")
# Downward compatibility/fallback
MODEL = os.getenv("OLLAMA_MODEL", os.getenv("LLM_MODEL", "glm-5:cloud"))

# ======================
# CORE FUNCTION (CALL OLLAMA)
# ======================
def ask_llm(prompt: str):
    base = OLLAMA_BASE_URL.rstrip('/')
    url = f"{base}/chat" if base.endswith('/api') else f"{base}/api/chat"

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": False
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=300)
        response.raise_for_status()
        return response.json()["message"]["content"]
    except Exception as e:
        return f"ERROR: {str(e)}"


# ======================
# MODE 1: CLI
# ======================
def run_cli():
    if len(sys.argv) < 2:
        print("Usage: python3 llm_gateway.py \"your prompt\"")
        return

    prompt = sys.argv[1]
    result = ask_llm(prompt)
    print("\n=== RESPONSE ===\n")
    print(result)


# ======================
# MODE 2: WEB API
# ======================
app = Flask(__name__)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_input = data.get("message", "")

    result = ask_llm(user_input)

    return jsonify({
        "model": MODEL,
        "reply": result
    })

# OpenAI compatible API proxy endpoint for AI Generator support
@app.route("/v1/chat/completions", methods=["POST"])
def chat_completions():
    data = request.get_json()
    messages = data.get("messages", [])
    
    # Use the model requested by the client, fallback to config MODEL
    req_model = data.get("model", MODEL)
    temperature = data.get("temperature", 0.7)
    base = OLLAMA_BASE_URL.rstrip('/')
    url = f"{base}/chat" if base.endswith('/api') else f"{base}/api/chat"
    payload = {
        "model": req_model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=300)
        response.raise_for_status()
        ollama_data = response.json()
        
        # Translate Ollama response format to OpenAI format
        return jsonify({
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1677652288,
            "model": MODEL,
            "system_fingerprint": "fp_44709d6fcb",
            "choices": [{
                "index": 0,
                "message": ollama_data.get("message", {"role": "assistant", "content": ""}),
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0
            }
        })
    except Exception as e:
        return jsonify({"error": {"message": str(e), "type": "server_error"}}), 500

def run_server():
    print(f"[INFO] Running API server on 0.0.0.0:5000")
    print(f"[INFO] Using model: {MODEL}")
    app.run(host="0.0.0.0", port=5000)


# ======================
# ENTRYPOINT
# ======================
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        run_server()
    else:
        run_cli()
