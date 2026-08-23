import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
import os
from datetime import datetime
from dotenv import load_dotenv

# Load .env from backend folder
load_dotenv(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        ".env"
    )
)

SENDER = os.getenv("EMAIL_SENDER")
PASSWORD = os.getenv("EMAIL_PASSWORD")
RECEIVER = os.getenv("EMAIL_RECEIVER")


def send_intruder_alert(snapshot_path: str = None):
    """Send email alert with snapshot when intruder is detected."""

    if not SENDER or not PASSWORD or not RECEIVER:
        print("[EMAIL] Skipped - Email credentials not configured.")
        return

    if SENDER == "skip@gmail.com":
        print("[EMAIL] Skipped - Placeholder email detected.")
        return

    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER
        msg["To"] = RECEIVER
        msg["Subject"] = "🚨 INTRUDER ALERT - HomeGuard AI"

        now = datetime.now().strftime("%d %B %Y at %I:%M %p")

        body = f"""
        <html>
        <body style="font-family: Arial; background:#0f0f1a; color:#e2e8f0; padding:20px;">

            <div style="
                max-width:550px;
                margin:auto;
                background:#1a202c;
                border-radius:12px;
                padding:30px;
                border:2px solid #e94560;
            ">

                <h2 style="color:#e94560;">
                    🚨 Intruder Detected!
                </h2>

                <p>
                    An <strong>unknown person</strong> has been detected by your
                    <strong>HomeGuard AI Security System</strong>.
                </p>

                <p>
                    <strong>📅 Detection Time:</strong> {now}
                </p>

                <p>
                    Please check your monitoring dashboard immediately.
                </p>

                <a href="http://localhost:5173"
                   style="
                        background:#e94560;
                        color:white;
                        padding:12px 20px;
                        text-decoration:none;
                        border-radius:8px;
                        display:inline-block;
                        margin-top:10px;
                   ">
                    Open Dashboard
                </a>

                <hr style="border-color:#2d3748; margin-top:25px;">

                <p style="font-size:12px; color:#a0aec0;">
                    HomeGuard AI — Automated Security Alert
                </p>

            </div>

        </body>
        </html>
        """

        msg.attach(MIMEText(body, "html"))

        # Attach snapshot if available
        if snapshot_path and os.path.exists(snapshot_path):
            with open(snapshot_path, "rb") as f:
                img = MIMEImage(f.read())
                img.add_header(
                    "Content-Disposition",
                    "attachment",
                    filename="intruder_snapshot.jpg"
                )
                msg.attach(img)

            print("[EMAIL] Snapshot attached.")

        # Send email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER, PASSWORD)
            server.sendmail(SENDER, RECEIVER, msg.as_string())

        print(f"[EMAIL] ✅ Alert sent successfully to {RECEIVER}")

    except smtplib.SMTPAuthenticationError:
        print("[EMAIL] ❌ Authentication failed.")
        print("[EMAIL] Please check your Gmail App Password in backend/.env")

    except Exception as e:
        print(f"[EMAIL] ❌ Failed to send alert: {e}")