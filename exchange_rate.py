import json
import os
import smtplib
import urllib.request
from datetime import date, timedelta
from email.message import EmailMessage
from html import escape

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


# Retrieve latest available exchange rate
current_date, current_rate = fetch_rate(API)

# Retrieve previous week's exchange rate
week_ago = date.fromisoformat(current_date) - timedelta(days=7)

previous_date, previous_rate = fetch_rate(
    f"{API}?date={week_ago.isoformat()}"
)

# Calculate weekly movement
difference = current_rate - previous_rate
percentage = (difference / previous_rate) * 100

if difference > 0:
    trend = "USD strengthened against INR"
    trend_color = "#15803d"
    trend_bg = "#dcfce7"
    trend_symbol = "▲"
elif difference < 0:
    trend = "USD weakened against INR"
    trend_color = "#dc2626"
    trend_bg = "#fee2e2"
    trend_symbol = "▼"
else:
    trend = "USD/INR remained unchanged"
    trend_color = "#64748b"
    trend_bg = "#f1f5f9"
    trend_symbol = "●"

# Check exchange rate thresholds
reached = [target for target in THRESHOLDS if current_rate >= target]

if reached:
    alert = "Target reached: " + ", ".join(
        f"₹{target}" for target in reached
    )
else:
    alert = "No target rates reached."

# Create threshold badges
threshold_html = ""

for target in THRESHOLDS:
    is_reached = current_rate >= target

    background = "#dcfce7" if is_reached else "#f1f5f9"
    text_color = "#166534" if is_reached else "#64748b"
    status = "Reached" if is_reached else "Not reached"

    threshold_html += f"""
    <span style="
        display:inline-block;
        background:{background};
        color:{text_color};
        padding:10px 14px;
        border-radius:20px;
        margin:4px;
        font-size:13px;
        font-weight:bold;
    ">
        ₹{target} | {status}
    </span>
    """

# Email subject
subject = f"USD/INR Daily Report | ₹{current_rate:.4f} | {current_date}"

# Plain-text fallback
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

# HTML email dashboard
html_body = f"""
<html>
<body style="
    margin:0;
    padding:20px;
    background:#f3f6fa;
    font-family:Arial,Helvetica,sans-serif;
    color:#1e293b;
">

<table role="presentation" width="100%" cellpadding="0" cellspacing="0">
<tr>
<td align="center">

<table role="presentation" width="100%" cellpadding="0"
       cellspacing="0"
       style="
           max-width:600px;
           background:#ffffff;
           border-radius:14px;
           overflow:hidden;
           border:1px solid #e2e8f0;
       ">

<!-- HEADER -->
<tr>
<td style="
    background:#15385c;
    color:#ffffff;
    padding:25px;
">
    <div style="font-size:21px;font-weight:bold;">
        USD → INR Daily Monitor
    </div>

    <div style="
        font-size:13px;
        margin-top:8px;
        color:#dbeafe;
    ">
        Latest published rate: {escape(current_date)}
    </div>
</td>
</tr>

<!-- CURRENT RATE -->
<tr>
<td align="center" style="
    background:#eaf7ee;
    padding:35px 20px;
">
    <div style="
        font-size:14px;
        color:#476456;
        font-weight:bold;
        letter-spacing:1px;
    ">
        CURRENT EXCHANGE RATE
    </div>

    <div style="
        font-size:48px;
        font-weight:bold;
        color:#087443;
        margin:12px 0;
    ">
        ₹{current_rate:.4f}
    </div>

    <div style="
        font-size:15px;
        color:#365647;
    ">
        1 USD = {current_rate:.4f} INR
    </div>
</td>
</tr>

<!-- WEEKLY COMPARISON -->
<tr>
<td style="padding:25px;">

    <div style="
        font-size:18px;
        font-weight:bold;
        margin-bottom:15px;
    ">
        Weekly Comparison
    </div>

    <table role="presentation" width="100%"
           cellpadding="0" cellspacing="0">
    <tr>

    <td width="50%" style="
        background:#f3f6fa;
        padding:15px;
        border-radius:8px;
    ">
        <div style="font-size:12px;color:#64748b;">
            Previous week ({escape(previous_date)})
        </div>

        <div style="
            font-size:23px;
            font-weight:bold;
            margin-top:8px;
        ">
            ₹{previous_rate:.4f}
        </div>
    </td>

    <td width="50%" style="
        background:{trend_bg};
        padding:15px;
        border-radius:8px;
    ">
        <div style="font-size:12px;color:#64748b;">
            Weekly Change
        </div>

        <div style="
            font-size:23px;
            font-weight:bold;
            color:{trend_color};
            margin-top:8px;
        ">
            {percentage:+.2f}%
        </div>
    </td>

    </tr>
    </table>

    <div style="
        margin-top:18px;
        color:{trend_color};
        font-size:14px;
        font-weight:bold;
    ">
        {trend_symbol} {escape(trend)}
    </div>

    <div style="
        margin-top:8px;
        color:#64748b;
        font-size:13px;
    ">
        Weekly difference: ₹{difference:+.4f}
    </div>

</td>
</tr>

<!-- TRANSFER ALERTS -->
<tr>
<td style="padding:0 25px 25px;">

    <div style="
        border-top:1px solid #e2e8f0;
        padding-top:22px;
        font-size:18px;
        font-weight:bold;
    ">
        Transfer Rate Alerts
    </div>

    <div style="margin-top:15px;">
        {threshold_html}
    </div>

    <div style="
        margin-top:18px;
        padding:14px;
        background:#f8fafc;
        border-radius:8px;
        font-size:13px;
        color:#475569;
    ">
        {escape(alert)}
    </div>

</td>
</tr>

<!-- FOOTER -->
<tr>
<td style="
    background:#f6f8fb;
    padding:20px 25px;
    color:#64748b;
    font-size:12px;
    line-height:1.6;
">
    Source:
    <a href="https://frankfurter.dev/">
        Frankfurter API
    </a>

    <br><br>

    These are reference exchange rates.
    Actual rates offered by Remitly, Wise, and other
    transfer providers may differ.

    <br><br>

    Automated USD/INR Daily Monitor
</td>
</tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""

# SMTP configuration
smtp_host = os.environ["SMTP_HOST"]
smtp_port = int(os.environ.get("SMTP_PORT", "587"))
smtp_user = os.environ["SMTP_USER"]
smtp_password = os.environ["SMTP_PASSWORD"]

# Create email
message = EmailMessage()

message["Subject"] = subject
message["From"] = smtp_user
message["To"] = RECIPIENT

# Plain-text fallback
message.set_content(body)

# HTML version
message.add_alternative(html_body, subtype="html")

# Send email
with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
    server.starttls()
    server.login(smtp_user, smtp_password)
    server.send_message(message)

print("HTML USD/INR report sent successfully.")
