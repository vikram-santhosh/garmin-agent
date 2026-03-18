# 🏃 Garmin Health Agent

A personal AI health coach that pulls your Garmin Connect data and generates detailed, honest health assessments using **Google Gemini 3.1 Pro**.

## What It Does

Fetches up to 14 days of your Garmin data across every key health metric and sends it to Gemini 3.1 Pro for a frank, data-driven assessment — no generic advice, just insights from *your* numbers.

### Metrics Fetched
| Category | Data Points |
|---|---|
| 💤 Sleep | Duration, stages (Deep/REM/Light), restlessness, sleep score |
| 🫀 Heart Rate | Resting HR, sleeping HR, daily average |
| 📊 HRV | Overnight HRV, 7-day average, status |
| 🔋 Body Battery | Peak, low, charge/drain patterns |
| 😤 Stress | Daily average, sleep stress score |
| 🩸 SpO2 | Overnight blood oxygen average + minimums |
| 🚶 Activity | Steps, intensity minutes, calories |
| 🏋️ Workouts | All logged activities with duration and distance |

## Setup

### 1. Clone & Install
```bash
git clone https://github.com/vikram-santhosh/garmin-agent.git
cd garmin-agent
pip install -r requirements.txt
pip install google-genai
```

### 2. Configure Credentials
```bash
cp .env.example .env
```

Edit `.env` with your details:
```env
GARMIN_EMAIL=your@email.com
GARMIN_PASSWORD=yourpassword
GCP_PROJECT=your-gcp-project-id
GCP_REGION=us-central1
GEMINI_API_KEY=your-gemini-api-key
```

Get your Gemini API key at [Google AI Studio](https://aistudio.google.com/apikey).

### 3. Run
```bash
# Last 7 days (default)
python garmin_agent.py

# Last 14 days
python garmin_agent.py --days 14

# Save report to file
python garmin_agent.py --days 14 --save

# Specify output path
python garmin_agent.py --days 7 --save --output ~/Desktop/health_report.md
```

## Example Output

```
============================================================
GARMIN HEALTH ASSESSMENT
============================================================

## Health Summary
Your baseline cardiovascular engine looks healthy — resting HR of 63 bpm.
However, your recovery is severely compromised...

## Key Observations
- Body Battery peaked at only 47 over the past 5 days
- SpO2 dipped to 86% during sleep — worth flagging to a doctor
- Zero intensity minutes logged this week

## Trends & Patterns
...

## Recommendations
...
```

## Security

- Your Garmin credentials are stored **only** in your local `.env` file
- `.env` is in `.gitignore` and will never be committed
- Garmin session tokens are cached at `~/.garmin_tokens.json` to avoid repeated logins
- The Gemini API key is also local — no data is stored externally beyond the API call

## Stack

- [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) — unofficial Garmin Connect API
- [`google-genai`](https://github.com/googleapis/python-genai) — Google Gemini SDK
- [`python-dotenv`](https://github.com/theskumar/python-dotenv) — credential management
