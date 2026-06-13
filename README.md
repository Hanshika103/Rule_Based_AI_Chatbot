# 🤖 Rule-Based AI Chatbot — NeuralChat

A production-quality, rule-based AI chatbot with a modern web interface, REST API backend, and extensible intent system.

---

## 📁 Project Structure

```
chatbot/
├── app.py                  # Flask backend & REST API
├── nlp_engine.py           # Core NLP: tokenizer, classifier, math evaluator
├── requirements.txt        # Python dependencies
├── data/
│   └── intents.json        # Knowledge base: intents, patterns, responses
├── templates/
│   └── index.html          # Chatbot UI (served by Flask)
├── static/
│   ├── css/style.css       # Dark-mode UI styles
│   └── js/chat.js          # Frontend logic
└── tests/
    └── test_chatbot.py     # Pytest test suite (30+ tests)
```

---

## ⚡ Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the server
```bash
python app.py
```

### 3. Open in browser
```
http://127.0.0.1:5000
```

---

## 🧠 How It Works

The NLP engine uses **multi-signal pattern matching**:

| Signal | Weight | Description |
|--------|--------|-------------|
| Jaccard Similarity | 40% | Keyword overlap between user input and patterns |
| TF-IDF Score | 35% | How well pattern tokens match user tokens |
| Substring Bonus | 15% | Full pattern found inside user input |
| Exact Match | 10% | Perfect match bonus |

A confidence threshold of **0.15** filters low-quality matches to the fallback intent.

---

## 🗂 Built-in Intents

| Tag | Example Triggers |
|-----|-----------------|
| greeting | "hello", "hi", "hey" |
| goodbye | "bye", "farewell" |
| thanks | "thank you", "thx" |
| about | "who are you", "what can you do" |
| help | "help me", "what can you help with" |
| time | "what time is it" |
| date | "what date is it today" |
| joke | "tell me a joke", "make me laugh" |
| math | "25 * 4 + 10" *(auto-detected)* |
| weather | "what's the weather" |
| motivate | "motivate me", "give me a quote" |
| programming | "best coding language", "learn python" |
| food | "what to eat", "hungry" |
| capital | "capital of France" |
| fallback | *(unrecognized input)* |

---

## ➕ Adding New Intents

### Option A — Edit JSON directly
Add a new object to `data/intents.json`:
```json
{
  "tag": "sports",
  "patterns": ["sports news", "who won the match", "cricket score"],
  "responses": ["Check ESPN or Cricbuzz for live scores!", "I don't have live data, but Google has the latest!"],
  "context": ""
}
```
Then hit **Reload Intents** in the sidebar (no restart needed).

### Option B — Via UI
Click **"➕ Add New Intent"** in the sidebar and fill the form.

### Option C — Via API
```bash
curl -X POST http://127.0.0.1:5000/api/intents/add \
  -H "Content-Type: application/json" \
  -d '{"tag":"sports","patterns":["cricket score","who won"],"responses":["Check ESPN!"]}'
```

---

## 🔌 REST API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Send a message, get a response |
| `/api/history` | GET | Retrieve conversation history |
| `/api/history/clear` | POST | Clear conversation |
| `/api/intents` | GET | List all intent tags |
| `/api/intents/add` | POST | Add a new intent dynamically |
| `/api/reload` | POST | Hot-reload intents from JSON |
| `/api/health` | GET | Health check |

### Example `/api/chat` call
```bash
curl -X POST http://127.0.0.1:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "tell me a joke"}'
```
**Response:**
```json
{
  "response": "Why do programmers prefer dark mode? Because light attracts bugs! 🐛",
  "tag": "joke",
  "confidence": 0.8125,
  "math_result": null
}
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

Expected: **30+ tests passing**

---

## 🌐 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `5000` | Server port |
| `DEBUG` | `true` | Flask debug mode |

---

## 🚀 Production Deployment

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

---

## 📝 License
MIT — free for personal and commercial use.