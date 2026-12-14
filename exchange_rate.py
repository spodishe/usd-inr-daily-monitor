import json
import os
import smtplib
import urllib.request
from datetime import date, timedelta
from email.message import EmailMessage

API = "https://api.frankfurter.dev/v2/rate/usd/inr"
RECIPIENT = os.environ["SMTP_USER"]
THRESHOLDS = [95, 97, 100]


def fetch_rate(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "USD-INR-Daily-Monitor/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)

    return data["date"], float(data["rate"])


# Get latest published exchange rate
current_date, current_rate = fetch_rate(API)

# Get rate from approximately one week earlier
week_ago = date.fromisoformat(current_date) - timedelta(days=7)

previous_date, previous_rate = fetch_rate(
    f"https://api.frankfurter.dev/v2/rate/usd/inr"
    f"?date={week_ago.isoformat()}"
)

# Calculate weekly movement
difference = current_rate - previous_rate
percentage = (difference / previous_rate) * 100

if difference > 0:
    trend = "USD strengthened against INR"
elif difference < 0:
    trend = "USD weakened against INR"
else:
    trend = "USD/INR remained unchanged"

# Check target rates
reached = [target for target in THRESHOLDS if current_rate >= target]

if reached:
    alert = (
        "TARGET ALERT: USD/INR has reached or exceeded "
        + ", ".join(f"₹{target}" for target in reached)
    )
else:
    alert = "No target rates reached."

# Prepare daily report
subject = f"USD/INR Daily Report | {current_date}"

body = f"""
USD TO INR DAILY EXCHANGE RATE REPORT

Latest published date: {current_date}
Current rate: ₹{current_rate:.4f}

WEEKLY COMPARISON

Previous date: {previous_date}
Previous rate: ₹{previous_rate:.4f}

Weekly change: ₹{difference:+.4f}
Percentage change: {percentage:+.2f}%

Trend: {trend}

EXCHANGE RATE ALERTS

{alert}

TARGET RATES
₹95 | ₹97 | ₹100

Source: Frankfurter API
https://frankfurter.dev/

Note: These are reference exchange rates.
Actual remittance rates may differ.
"""

print(body)

# Send email using SMTP credentials stored in GitHub Secrets
smtp_host = os.environ["SMTP_HOST"]
smtp_port = int(os.environ.get("SMTP_PORT", "587"))
smtp_user = os.environ["SMTP_USER"]
smtp_password = os.environ["SMTP_PASSWORD"]

message = EmailMessage()
message["Subject"] = subject
message["From"] = smtp_user
message["To"] = RECIPIENT
message.set_content(body)

with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
    server.starttls()
    server.login(smtp_user, smtp_password)
    server.send_message(message)

print("Daily email sent successfully.")
