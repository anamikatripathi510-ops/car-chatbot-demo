# Car Chatbot

A chatbot for car dealerships. It answers in English or Russian, checks whether a car is in stock, and helps customers book a test drive.

## Try it
- Chat page: open `/demo` on your deployed URL.
- API docs (for developers): `/docs`.

On the chat page, pick a language from the dropdown (English / Русский), tap a quick-reply button or type a message, and press Enter or Send.

## Add your own data
1. `cars.json`: list your cars. Each car needs `name`, `available` (true/false) and `link`.
2. `scripts.json`: your reply scripts. Each entry needs `id`, `user_says` and `reply`.
3. Commit the changes. Render redeploys automatically in 1-2 minutes.

## Change the company name
In `app.py`, replace "Car Assistant" in two places:
- the `<title>` tag
- the `<div class="title">` line

The greeting and quick-reply buttons are in the `T` object near the bottom of `app.py` (one block for `en`, one for `ru`).

## Setup
1. Get a Gemini API key from aistudio.google.com.
2. In Render, open your service, go to Environment, and add:
   - Key: `GEMINI_API_KEY`
   - Value: your key
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`

## API
`POST /chat` with JSON body:

```json
{"message": "Do you have a Toyota Camry?", "lang": "ru"}
```

Use `"lang": "ru"` for Russian replies or `"lang": "en"` for English.
The response contains `reply`, `branch` and `car_found` (true only when the car exists and is available).

## Notes
- Free Render instances sleep after inactivity. The first request can take about 50 seconds.
- Never put your API key in the code or in GitHub.
- The bot treats each message separately and does not remember earlier messages.
