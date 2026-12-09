import json
import os
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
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

    
PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Car Chatbot Demo</title></head>
<body style="font-family:sans-serif;max-width:500px;margin:20px auto;padding:10px">
<h3>Car Chatbot Demo</h3>
<select id="lang"><option value="en">English</option><option value="ru">Русский</option></select>
<div id="log" style="border:1px solid #ccc;height:300px;overflow:auto;margin:10px 0;padding:8px"></div>
<input id="msg" style="width:70%;padding:8px" placeholder="Type a message">
<button onclick="send()" style="padding:8px">Send</button>
<script>
function add(who, text){
  const p=document.createElement('p');
  p.textContent=who+': '+text;
  document.getElementById('log').appendChild(p);
}
async function send(){
  const m=document.getElementById('msg');
  if(!m.value.trim()) return;
  add('You', m.value);
  const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({message:m.value,lang:document.getElementById('lang').value})});
  const d=await r.json();
  add('Bot', d.reply);
  m.value='';
  const log=document.getElementById('log'); log.scrollTop=log.scrollHeight;
}
</script></body></html>"""


@app.get("/demo", response_class=HTMLResponse)
def demo():
    return PAGE
