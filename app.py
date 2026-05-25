import json
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

app = Flask(__name__)
CORS(app)

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/style.css")
def style():
    return send_from_directory(".", "style.css")

@app.route("/script.js")
def script():
    return send_from_directory(".", "script.js")

def get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env")
    return genai.Client(api_key=api_key)

def call_gemini(client, system, user, model="gemini-2.5-flash"):
    response = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
            temperature=0.3,
        ),
    )
    return response.text.strip()

@app.route("/api/summarize", methods=["POST"])
def summarize():
    data   = request.json
    text   = data.get("text", "").strip()
    length = data.get("length", "medium")
    if not text:
        return jsonify({"error": "No text provided"}), 400
    length_map = {
        "short":  "one concise sentence",
        "medium": "two or three sentences",
        "long":   "a detailed paragraph",
    }
    system = "You are a precise summarisation assistant. Return only the summary — no preamble, no labels, no markdown."
    prompt = f"Summarise the following text in {length_map.get(length, 'two or three sentences')}:\n\n{text}"
    try:
        result = call_gemini(get_client(), system, prompt)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/translate", methods=["POST"])
def translate():
    data = request.json
    text = data.get("text", "").strip()
    lang = data.get("lang", "Spanish")
    if not text:
        return jsonify({"error": "No text provided"}), 400
    system = "You are a professional translator. Return only the translated text — no preamble, no labels, no markdown."
    prompt = f"Translate the following text into {lang}:\n\n{text}"
    try:
        result = call_gemini(get_client(), system, prompt)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/sentiment", methods=["POST"])
def sentiment():
    data     = request.json
    text     = data.get("text", "").strip()
    detailed = data.get("detailed", False)
    if not text:
        return jsonify({"error": "No text provided"}), 400
    try:
        client = get_client()
        if detailed:
            system = (
                "You are a sentiment analysis expert. "
                "Respond ONLY with a valid JSON object — no markdown fences, no extra text. "
                "Keys: label (Positive/Negative/Neutral/Mixed), score (float 0.0-1.0), "
                "emotions (array of up to 3 strings), reasoning (one sentence)."
            )
            prompt = f"Analyse the sentiment of this text:\n\n{text}"
            raw    = call_gemini(client, system, prompt)
            clean  = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return jsonify({"result": json.loads(clean), "detailed": True})
        else:
            system = "Reply with exactly one word — Positive, Negative, Neutral, or Mixed. No punctuation."
            prompt = f"What is the sentiment of this text?\n\n{text}"
            raw    = call_gemini(client, system, prompt)
            return jsonify({"result": raw.strip().capitalize(), "detailed": False})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("🚀 AI Toolkit API running at http://localhost:5000")
    app.run(debug=True, port=5000)