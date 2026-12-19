
import os
import smtplib
from pathlib import Path
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from dotenv import load_dotenv


# Load the project's root .env file reliably.
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")

SENDER = os.getenv("EMAIL_SENDER")
PASSWORD = os.getenv("EMAIL_PASSWORD")
RECEIVER = os.getenv("EMAIL_RECEIVER")


def send_intruder_alert(snapshot_path: str = None):
    """Send an email notification with an optional snapshot."""

    if not SENDER or not PASSWORD or not RECEIVER:
        print("[EMAIL] Skipped: email settings are missing in .env")
        return False

    if SENDER.strip().lower() == "skip@gmail.com":
        print("[EMAIL] Skipped: placeholder email configured.")
        return False

    try:
        msg = MIMEMultipart("related")
        msg["From"] = SENDER
        msg["To"] = RECEIVER
        msg["Subject"] = "INTRUDER ALERT - HomeGuard AI"

        current_time = datetime.now().strftime("%d %B %Y at %I:%M %p")

        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #e94560;">Intruder Detected!</h2>
            <p>An unknown person was detected by your HomeGuard AI
               security system.</p>
            <p><strong>Detection time:</strong> {current_time}</p>
            <p>Please check your HomeGuard AI dashboard.</p>
            <p>HomeGuard AI - Automated Security Alert</p>
        </body>
        </html>
        """

        msg.attach(MIMEText(body, "html"))

        # Attach the detection snapshot if it exists.
        if snapshot_path:
            image_path = Path(snapshot_path)

            if image_path.is_file():
                with image_path.open("rb") as image_file:
                    image = MIMEImage(image_file.read())

                image.add_header(
                    "Content-Disposition",
                    "attachment",
                    filename="intruder_snapshot.jpg"
                )

                msg.attach(image)
                print("[EMAIL] Snapshot attached.")
            else:
                print("[EMAIL] Snapshot file not found; sending email without it.")

        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=20
        ) as server:
            server.login(SENDER, PASSWORD)
            server.sendmail(
                SENDER,
                [address.strip() for address in RECEIVER.split(",")],
                msg.as_string()
            )

        print(f"[EMAIL] Alert successfully sent to {RECEIVER}")
        return True

    except smtplib.SMTPAuthenticationError:
        print("[EMAIL] Authentication failed. Check your Gmail App Password.")
        return False

    except Exception as error:
        print(f"[EMAIL] Failed to send alert: {error}")
        return False
