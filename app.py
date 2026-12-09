import json
import os
import requests
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Branch Chatbot API")

KEY = os.environ.get("GEMINI_API_KEY", "")
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

SCRIPTS = json.load(open("scripts.json", encoding="utf-8"))
CARS = json.load(open("cars.json", encoding="utf-8"))


class ChatRequest(BaseModel):
    message: str
    lang: str = "en"


def gemini(prompt, as_json=False):
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    r = requests.post(URL, params={"key": KEY}, json=body, timeout=60)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


@app.get("/")
def root():
    return {"message": "Branch chatbot is running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(req: ChatRequest):
    branches = "\n".join(f'{b["id"]}: {b["user_says"]}' for b in SCRIPTS)
    car_names = ", ".join(c["name"] for c in CARS)
    prompt = f"""Match the customer message to ONE branch of a sales script.
Branches:
{branches}
Cars in catalog: {car_names}
Customer message: {req.message}
Return JSON only: {{"branch_id": "<id or none>", "car": "<exact car name from catalog or null>"}}"""
    try:
        pick = json.loads(gemini(prompt, as_json=True))
        if not isinstance(pick, dict):
            pick = {}
    except Exception:
        pick = {}

    branch = next((b for b in SCRIPTS if b["id"] == pick.get("branch_id")), None)
    reply = branch["reply"] if branch else "Let me connect you with a manager."

    car_info = None
    for c in CARS:
        if str(pick.get("car")).lower() == c["name"].lower():
            car_info = c
    if car_info:
        if car_info["available"]:
            reply += f' {car_info["name"]} is available: {car_info["link"]}'
        else:
            reply += f' Sorry, {car_info["name"]} is not available right now.'

    if req.lang == "ru":
        reply = gemini("Translate to Russian. Return only the translation:\n" + reply)

    car_found = bool(car_info and car_info["available"])
    return {"reply": reply, "branch": pick.get("branch_id"), "car_found": car_found}

    
