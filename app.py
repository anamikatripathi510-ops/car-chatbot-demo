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

    
PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Car Assistant</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#eef1f6;height:100vh;display:flex;justify-content:center;align-items:center}
.app{width:100%;max-width:460px;height:100vh;max-height:760px;background:#fff;display:flex;flex-direction:column;border-radius:16px;overflow:hidden;box-shadow:0 10px 40px rgba(0,0,0,.15)}
@media(max-width:480px){.app{max-height:none;border-radius:0}}
.head{background:linear-gradient(135deg,#1f3a93,#3b5bdb);color:#fff;padding:16px 18px;display:flex;align-items:center;justify-content:space-between}
.title{font-weight:600;font-size:17px}
.sub{font-size:12px;opacity:.85;margin-top:2px}
select{border:0;border-radius:8px;padding:6px 8px;font-size:13px}
#log{flex:1;overflow-y:auto;padding:16px;background:#f7f8fc;display:flex;flex-direction:column;gap:10px}
.m{max-width:80%;padding:10px 14px;border-radius:16px;font-size:14.5px;line-height:1.45;word-wrap:break-word}
.bot{background:#fff;border:1px solid #e3e6ef;align-self:flex-start;border-bottom-left-radius:4px}
.you{background:#3b5bdb;color:#fff;align-self:flex-end;border-bottom-right-radius:4px}
.m a{color:inherit;text-decoration:underline;word-break:break-all}
#chips{display:flex;gap:8px;flex-wrap:wrap;padding:0 16px 10px;background:#f7f8fc}
.chip{border:1px solid #3b5bdb;color:#3b5bdb;background:#fff;border-radius:16px;padding:6px 12px;font-size:13px;cursor:pointer}
.bar{display:flex;gap:8px;padding:12px;border-top:1px solid #e3e6ef;background:#fff}
input{flex:1;border:1px solid #d5d9e5;border-radius:22px;padding:11px 16px;font-size:15px;outline:none}
input:focus{border-color:#3b5bdb}
button.send{background:#3b5bdb;color:#fff;border:0;border-radius:22px;padding:0 20px;font-size:15px;cursor:pointer}
button.send:disabled{opacity:.6}
</style></head>
<body>
<div class="app">
  <div class="head">
    <div><div class="title">Car Assistant</div><div class="sub">Online</div></div>
    <select id="lang" onchange="setLang()">
      <option value="en">English</option>
      <option value="ru">Русский</option>
    </select>
  </div>
  <div id="log"></div>
  <div id="chips"></div>
  <div class="bar">
    <input id="msg" autocomplete="off">
    <button class="send" id="btn" onclick="send()">Send</button>
  </div>
</div>
<script>
const T={
 en:{hello:'Hello! I can help you find a car or book a test drive.',ph:'Type your message...',send:'Send',err:'Something went wrong. Please try again.',chips:['Do you have a Toyota Camry?','Do you have a BMW X5?','I want a test drive']},
 ru:{hello:'Здравствуйте! Я помогу подобрать автомобиль или записаться на тест-драйв.',ph:'Введите сообщение...',send:'Отправить',err:'Что-то пошло не так. Попробуйте ещё раз.',chips:['У вас есть Toyota Camry?','У вас есть BMW X5?','Я хочу записаться на тест-драйв']}
};
const log=document.getElementById('log');
const msg=document.getElementById('msg');
const btn=document.getElementById('btn');
function lang(){return document.getElementById('lang').value;}
function add(cls,text){
  const d=document.createElement('div');
  d.className='m '+cls;
  text.split(/(https?:\/\/\S+)/).forEach(function(part){
    if(/^https?:\/\//.test(part)){
      const a=document.createElement('a');
      a.href=part;a.target='_blank';a.textContent=part;d.appendChild(a);
    }else{d.appendChild(document.createTextNode(part));}
  });
  log.appendChild(d);
  log.scrollTop=log.scrollHeight;
  return d;
}
function setLang(){
  const t=T[lang()];
  msg.placeholder=t.ph;
  btn.textContent=t.send;
  const c=document.getElementById('chips');
  c.innerHTML='';
  t.chips.forEach(function(text){
    const s=document.createElement('span');
    s.className='chip';s.textContent=text;
    s.onclick=function(){send(text);};
    c.appendChild(s);
  });
  add('bot',t.hello);
}
async function send(preset){
  const text=(typeof preset==='string'?preset:msg.value).trim();
  if(!text) return;
  add('you',text);
  msg.value='';
  btn.disabled=true;
  const typing=add('bot','...');
  try{
    const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text,lang:lang()})});
    const d=await r.json();
    typing.remove();
    add('bot',d.reply||T[lang()].err);
  }catch(e){
    typing.remove();
    add('bot',T[lang()].err);
  }
  btn.disabled=false;
  msg.focus();
}
msg.addEventListener('keydown',function(e){if(e.key==='Enter')send();});
setLang();
</script>
</body></html>"""
@app.get("/demo", response_class=HTMLResponse)
def demo():
    return PAGE
