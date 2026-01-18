import os
import json
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel

# ----------------------------
# LOAD ENV
# ----------------------------
load_dotenv()
API_KEY = os.getenv("OPENROUTER_API_KEY")

API_URL = "https://openrouter.ai/api/v1/chat/completions"

# ----------------------------
# APP
# ----------------------------
app = FastAPI(title="Diyaa Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# LOAD DATASETS
# ----------------------------
with open("QA.json", "r", encoding="utf-8") as f:
    qa_data = json.load(f)

with open("Summaries.json", "r", encoding="utf-8") as f:
    summary_raw = json.load(f)

# flatten summaries (VERY IMPORTANT)
summary_data = []

def flatten(data):
    if isinstance(data, dict):
        summary_data.append(data)
    elif isinstance(data, list):
        for i in data:
            flatten(i)

flatten(summary_raw)

# ----------------------------
# REQUEST MODEL
# ----------------------------
class ChatRequest(BaseModel):
    question: str

# ----------------------------
# GREETINGS
# ----------------------------
GREETINGS = [
    "hi", "hello", "hey",
    "assalam", "assalamualaikum",
    "salam", "hii", "helo"
]

# ----------------------------
# DATASET SEARCH
# ----------------------------
def search_dataset(question: str):
    q = question.lower().strip()

    if q in GREETINGS or len(q.split()) <= 1:
        return None

    # 1️⃣ QA.json exact match
    for item in qa_data:
        if q == item.get("question", "").lower().strip():
            return item.get("answer")

    # 2️⃣ Summaries.json search
    for item in summary_data:
        searchable = ""
        searchable += item.get("topic", "") + " "
        searchable += item.get("short_explanation", "") + " "

        if isinstance(item.get("key_points"), list):
            searchable += " ".join(item["key_points"])

        if q in searchable.lower():
            answer = f"📘 {item.get('topic','')}\n\n"
            answer += item.get("short_explanation", "")

            if item.get("key_points"):
                answer += "\n\nKey Points:\n"
                for kp in item["key_points"]:
                    answer += f"- {kp}\n"

            return answer

    return None

# ----------------------------
# CHAT ENDPOINT
# ----------------------------
@app.post("/chat")
def chat(payload: ChatRequest):

    question = payload.question.strip()

    # 1️⃣ DATASET
    dataset_answer = search_dataset(question)
    if dataset_answer:
        return {
            "answer": dataset_answer,
            "source": "dataset"
        }

    # 2️⃣ LLM FALLBACK
    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "Diyaa Chatbot"
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a friendly learning assistant for kids. Keep answers short and simple."
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                "temperature": 0.6,
                "max_tokens": 300
            },
            timeout=60
        )

        data = response.json()
        ai_reply = data["choices"][0]["message"]["content"]

        return {
            "answer": ai_reply,
            "source": "ai"
        }

    except Exception:
        return {
            "answer": "AI service not reachable ❌"
        }

# ----------------------------
# ROOT (TEST)
# ----------------------------
@app.get("/")
def root():
    return {"status": "Diyaa backend running ✅"}
