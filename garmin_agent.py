#!/usr/bin/env python3
"""
Garmin Health Agent
Pulls data from Garmin Connect and gets a Claude health assessment.
"""

import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

GARMIN_EMAIL = os.getenv("GARMIN_EMAIL")
GARMIN_PASSWORD = os.getenv("GARMIN_PASSWORD")
GCP_PROJECT = os.getenv("GCP_PROJECT", "gen-lang-client-0579831205")
GCP_REGION = os.getenv("GCP_REGION", "us-east5")
TOKEN_STORE = Path.home() / ".garmin_tokens"


# ---------------------------------------------------------------------------
# Garmin data fetching
# ---------------------------------------------------------------------------

def get_garmin_client():
    import garminconnect
    import shutil

    if TOKEN_STORE.exists():
        try:
            client = garminconnect.Garmin()
            client.login(str(TOKEN_STORE))
            return client
        except Exception:
            shutil.rmtree(TOKEN_STORE, ignore_errors=True)

    if not GARMIN_EMAIL:
        print("GARMIN_EMAIL not set. Add it to .env or export it.")
        sys.exit(1)

    password = GARMIN_PASSWORD
    if not password:
        import getpass
        password = getpass.getpass(f"Garmin password for {GARMIN_EMAIL}: ")

    def prompt_mfa():
        return input("Garmin MFA code (check your email/app): ").strip()

    client = garminconnect.Garmin(GARMIN_EMAIL, password, prompt_mfa=prompt_mfa)
    client.login()
    TOKEN_STORE.mkdir(parents=True, exist_ok=True)
    client.garth.dump(str(TOKEN_STORE))
    print(f"Session cached at {TOKEN_STORE}")
    return client


def safe_get(fn, *args, label="", **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print(f"  [skip] {label}: {e}")
        return None


def fetch_garmin_data(days: int = 7) -> dict:
    client = get_garmin_client()

    today = date.today()
    start = today - timedelta(days=days - 1)
    start_str = start.isoformat()
    today_str = today.isoformat()

    print(f"Fetching {days} days of data ({start_str} → {today_str})...")

    data = {
        "date_range": {"start": start_str, "end": today_str, "days": days},
    }

    print("  steps...")
    data["steps"] = safe_get(
        client.get_steps_data, today_str, label="steps"
    )

    print("  sleep...")
    data["sleep"] = safe_get(
        client.get_sleep_data, today_str, label="sleep"
    )

    print("  HRV...")
    data["hrv"] = safe_get(
        client.get_hrv_data, today_str, label="hrv"
    )

    print("  body battery / stress...")
    data["body_battery"] = safe_get(
        client.get_body_battery, start_str, today_str, label="body battery"
    )
    data["stress"] = safe_get(
        client.get_stress_data, today_str, label="stress"
    )

    print("  heart rate...")
    data["heart_rate"] = safe_get(
        client.get_heart_rates, today_str, label="heart rate"
    )

    print("  SpO2 / respiration...")
    data["spo2"] = safe_get(
        client.get_spo2_data, today_str, label="SpO2"
    )
    data["respiration"] = safe_get(
        client.get_respiration_data, today_str, label="respiration"
    )

    print("  activities...")
    data["activities"] = safe_get(
        client.get_activities_by_date, start_str, today_str, label="activities"
    )

    print("  user profile / stats...")
    data["stats"] = safe_get(
        client.get_stats, today_str, label="stats"
    )
    data["user_profile"] = safe_get(
        client.get_user_profile, label="user profile"
    )

    return data


# ---------------------------------------------------------------------------
# Claude assessment
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a personal health coach and data analyst.
The user has provided their Garmin Connect health data covering the past several days.

Your job:
1. Summarize the key metrics clearly (sleep, HRV, steps, body battery, stress, SpO2, workouts).
2. Identify any patterns, anomalies, or concerning trends.
3. Give concrete, actionable recommendations.
4. Be direct — flag anything that looks off, even if minor.

Format your response with clear sections:
## Health Summary
## Key Observations
## Trends & Patterns
## Recommendations
## Anything Worth Watching
"""


def get_gemini_assessment(data: dict) -> str:
    from google import genai

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    # Trim data to avoid hitting token limits
    payload = json.dumps(data, indent=2, default=str)
    if len(payload) > 80_000:
        if data.get("activities") and len(data["activities"]) > 20:
            data["activities"] = data["activities"][:20]
        payload = json.dumps(data, indent=2, default=str)

    prompt = f"""{SYSTEM_PROMPT}

Here is my Garmin Connect health data for the past {data['date_range']['days']} days:

```json
{payload}
```

Please analyze this and give me your honest health assessment."""

    print(f"Sending to Gemini 3.1 Pro...")
    response = client.models.generate_content(
        model="gemini-3.1-pro-preview",
        contents=prompt,
    )
    return response.text


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Garmin health agent powered by Claude")
    parser.add_argument("--days", type=int, default=7, help="Days of history to fetch (default: 7)")
    parser.add_argument("--save", action="store_true", help="Save report to ~/garmin_health_report.md")
    parser.add_argument("--json-only", action="store_true", help="Dump raw Garmin JSON and exit")
    args = parser.parse_args()

    data = fetch_garmin_data(days=args.days)

    if args.json_only:
        print(json.dumps(data, indent=2, default=str))
        return

    assessment = get_gemini_assessment(data)

    print("\n" + "=" * 60)
    print("GARMIN HEALTH ASSESSMENT")
    print("=" * 60)
    print(assessment)

    if args.save:
        out = Path.home() / "garmin_health_report.md"
        out.write_text(f"# Garmin Health Report\n*{date.today()}*\n\n{assessment}\n")
        print(f"\nReport saved to {out}")


if __name__ == "__main__":
    main()
