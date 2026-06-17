# PowerGuard with Google Gemini API — Setup Guide

This document explains how to enable the Google Gemini API for real-time AI-powered Arabic diagnostics in PowerGuard.

---

## What is the Gemini Integration?

PowerGuard can use **Google Gemini** (instead of Claude) to generate:
- Real-time Arabic technical explanations of grid faults
- Outage predictions and load analysis
- Load management recommendations (e.g., AC startup warnings)
- Multi-language support (Arabic and English)

The system works in **two modes**:
1. **Test Mode** (default) — Rule-based simulated responses, no API calls
2. **Real Mode** — Live calls to Google Gemini API

---

## Getting Started with Google Gemini API

### Step 1: Create a Google Cloud Account

1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Click **"Get API Key"** or sign in with your Google account
3. Click **"Create API Key"** in the dropdown

### Step 2: Copy Your API Key

- Google AI Studio will generate a free API key
- Copy the key — it looks like: `AIza...` (starts with `AIza`)
- **Keep this key secret!** Don't commit it to GitHub

### Step 3: Add the Key to PowerGuard

#### On Windows (Development)

Edit `.env` in `powerguard-backend/`:

```env
GEMINI_API_KEY=AIza_YOUR_KEY_HERE
POWERGUARD_MODE=real
```

#### On Raspberry Pi (Production)

SSH into the Pi and edit the environment:

```bash
cd ~/PowerGuard/powerguard-backend
nano .env
```

Set:
```env
GEMINI_API_KEY=AIza_YOUR_KEY_HERE
POWERGUARD_MODE=real
```

Save and exit (`Ctrl+O`, `Enter`, `Ctrl+X`).

### Step 4: Install Dependencies

The `requirements.txt` now includes `google-generativeai`. Install it:

```bash
# On Windows
cd powerguard-backend
.\venv\Scripts\activate
pip install -r requirements.txt

# On Raspberry Pi
cd ~/PowerGuard/powerguard-backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 5: Restart the Backend

```bash
# On Windows (in PowerShell)
# Kill the running backend (Ctrl+C), then:
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# On Raspberry Pi
sudo systemctl restart powerguard-backend
```

Check the logs:
```bash
sudo journalctl -u powerguard-backend -f
# You should see: "Sending chat query to Google Gemini API..."
```

---

## Testing the Integration

### 1. Open the Dashboard

Go to: `http://localhost:8000` (Windows) or `http://YOUR_PI_IP:8000` (Pi)

### 2. Click the "AI OPERATOR TERMINAL" Tab

This opens the AI chatbot that communicates with Gemini.

### 3. Try a Query

Type in English or Arabic:

**English examples:**
- "Are there indicators of an outage in the next 15 minutes?"
- "Can I safely run the AC now?"
- "What are the current sensor readings?"

**Arabic examples:**
- "هل توجد مؤشرات على انقطاع الطاقة خلال الـ 15 دقيقة القادمة؟"
- "تحليل استقرار الأحمال وتشغيل المكيفات"
- "ما هي القراءات الحالية المكتشفة من الحساسات؟"

### 4. Verify Gemini Is Being Called

Open browser **Developer Console** (`F12`):
1. Click **Network** tab
2. Look for requests to `/chat`
3. Check the response — should include real Gemini analysis (not simulation mode)

Alternatively, check backend logs:
```bash
sudo journalctl -u powerguard-backend -f | grep "Sending chat query"
```

---

## Troubleshooting

### "Gemini API request failed" Warning

If you see this in the dashboard, check:

1. **Is the API key valid?**
   ```bash
   cat .env | grep GEMINI_API_KEY
   # Should show: GEMINI_API_KEY=AIza_...
   ```

2. **Is the backend restarted?**
   ```bash
   sudo systemctl restart powerguard-backend
   sudo journalctl -u powerguard-backend -f
   # Look for: "Sending chat query to Google Gemini API..."
   ```

3. **Is POWERGUARD_MODE set to 'real'?**
   ```bash
   cat .env | grep POWERGUARD_MODE
   # Should show: POWERGUARD_MODE=real
   ```

4. **Check internet connection**
   ```bash
   curl https://generativelanguage.googleapis.com/v1beta/models
   # Should return a response (may require auth, but shows connectivity)
   ```

### API Key Errors

**Error: "401 Unauthorized"**
- API key is invalid or expired
- Generate a new one at [Google AI Studio](https://aistudio.google.com/)

**Error: "403 Forbidden"**
- API quota exceeded (free tier limit reached)
- Wait 24 hours or upgrade to a paid plan

**Error: "Connection timeout"**
- Internet connection issue on the Pi
- Check WiFi: `iwconfig` or `nmcli`

### Chatbot Shows Simulation Mode Messages

If the dashboard says "Simulation Mode (Test Mode)" when you send a message:

1. Check `.env`:
   ```bash
   grep -E "GEMINI_API_KEY|POWERGUARD_MODE" .env
   ```

2. Make sure both are set:
   ```env
   GEMINI_API_KEY=AIza_YOUR_KEY_HERE
   POWERGUARD_MODE=real
   ```

3. Restart backend:
   ```bash
   sudo systemctl restart powerguard-backend
   ```

---

## Reverting to Test Mode

If you want to disable Gemini and go back to simulated responses:

Edit `.env`:
```env
POWERGUARD_MODE=test
```

Restart:
```bash
sudo systemctl restart powerguard-backend
```

The system will automatically fall back to rule-based responses even if the API key is present.

---

## Costs and Quotas

- **Free tier (Gemini API)**: 
  - 60 requests per minute
  - Up to 2 requests per 60 seconds per user
  - Requests limited by content size
  - See [pricing](https://ai.google.dev/pricing)

- **Cost per request**: Minimal (tokens-based)

For a typical home/facility monitoring setup (10-20 queries per hour), the free tier is more than sufficient.

---

## System Behavior

### In Test Mode (POWERGUARD_MODE=test)
- Responses are generated locally using rule-based logic
- No API calls are made
- Dashboard shows: "Simulation Mode (Test Mode) is active"
- No latency issues
- No internet required

### In Real Mode (POWERGUARD_MODE=real)
- Each message is sent to Google Gemini API
- Responses are context-aware (includes live telemetry)
- Dashboard shows: Mode is "real"
- 1-3 second latency typical
- Internet connection required
- Falls back to Test Mode automatically if API fails

---

## Advanced: Custom System Prompts

The AI system prompt (context/instructions for Gemini) is defined in:

```
powerguard-backend/app/routes/chat.py
```

Section: `SYSTEM_PROMPT = """..."""`

You can customize it to:
- Change the AI's persona
- Add specialized domain knowledge
- Modify response language/style
- Adjust outage prediction thresholds

Example modification:
```python
SYSTEM_PROMPT = """You are the PowerGuard AI Grid Control Room Copilot...
Additional instruction: Always include Arabic safety disclaimers in responses.
"""
```

Then restart the backend.

---

## Reporting Issues

If Gemini integration isn't working:

1. Share **backend logs** (last 50 lines):
   ```bash
   sudo journalctl -u powerguard-backend --no-pager -n 50
   ```

2. Share **chat request/response** from browser DevTools (`F12` → Network → `/chat`)

3. Verify `.env` values (without exposing the actual API key)

---

*PowerGuard AI + Google Gemini — Building resilient electricity monitoring for Iraq.*
