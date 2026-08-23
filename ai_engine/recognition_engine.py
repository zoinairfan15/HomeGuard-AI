"""
Main AI Recognition Engine
Runs separately from the backend.

Command:
python ai_engine/recognition_engine.py
"""

import cv2
import sys
import os
import uuid
import time
import winsound

# Allow importing backend modules
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from database import get_connection
from utils.face_utils import extract_embedding, identify_face
from utils.email_alert import send_intruder_alert
from yolo_detector import detect_persons, draw_boxes
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))# ---------------------------------------------------
# Configuration
# ---------------------------------------------------

SNAPSHOT_DIR = os.path.join(
    os.path.dirname(__file__),
    "..",
    "backend",
    "photos",
    "snapshots"
)

os.makedirs(SNAPSHOT_DIR, exist_ok=True)

CAMERA_SOURCE = int(os.getenv("CAMERA_SOURCE", 0))

COOLDOWN_SECONDS = 30

FRAME_SKIP = 3


# ---------------------------------------------------
# Database Functions
# ---------------------------------------------------

def get_known_members():
    """
    Fetch all registered members from database.
    """

    try:
        conn = get_connection()

        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, name, face_embedding
            FROM known_members
            WHERE face_embedding IS NOT NULL
        """)

        members = cursor.fetchall()

        cursor.close()
        conn.close()

        return members

    except Exception as e:

        print(f"[DB ERROR] {e}")

        return []


def save_alert_to_db(snapshot_path):
    """
    Save intruder snapshot into alerts table.
    """

    try:

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO alerts(label, snapshot_path)
            VALUES(%s,%s)
            """,
            ("INTRUDER", snapshot_path)
        )

        conn.commit()

        cursor.close()

        conn.close()

        print("[DB] Alert stored successfully.")

    except Exception as e:

        print(f"[DB ERROR] {e}")


# ---------------------------------------------------
# Main Recognition Loop
# ---------------------------------------------------

def main():

    print("=" * 55)
    print("      HomeGuard AI Recognition Engine")
    print("=" * 55)

    cap = cv2.VideoCapture(CAMERA_SOURCE)

    if not cap.isOpened():

        print(f"[ERROR] Unable to open camera {CAMERA_SOURCE}")

        return

    print(f"[CAM] Camera opened successfully ({CAMERA_SOURCE})")
    print("[ENGINE] Press 'Q' to quit.\n")

    members_cache = []

    last_refresh = 0

    last_alert_time = 0

    frame_count = 0

    while True:

        ret, frame = cap.read()

        if not ret:

            print("[ERROR] Unable to read frame.")

            break

        frame_count += 1

        # Refresh members every 30 seconds
        if time.time() - last_refresh > 30:

            members_cache = get_known_members()

            last_refresh = time.time()

            print(f"[DB] Loaded {len(members_cache)} known member(s).")

        # Skip frames to improve performance
        if frame_count % FRAME_SKIP != 0:

            cv2.imshow("Intruder Detection System", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

            continue

        boxes = detect_persons(frame)

        labels = []

        intruder_found = False

        for (x1, y1, x2, y2, conf) in boxes:

            face_crop = frame[y1:y2, x1:x2]

            if face_crop.size == 0:

                labels.append("Unknown")

                continue

            # Temporary image path
            temp_dir = os.getenv("TEMP")

            temp_path = os.path.join(
                temp_dir,
                f"face_{uuid.uuid4()}.jpg"
            )

            cv2.imwrite(temp_path, face_crop)

            embedding = extract_embedding(temp_path)

            try:
                os.remove(temp_path)
            except:
                pass

            if embedding:

                if len(members_cache) > 0:

                    label = identify_face(
                        embedding,
                        members_cache
                    )

                else:

                    label = "No Members"

            else:

                label = "Unknown"

            labels.append(label)

            if label == "INTRUDER":

                intruder_found = True

                    # --------------------------------------------------
        # Trigger alert if intruder found
        # --------------------------------------------------

        if intruder_found:

            current_time = time.time()

            if current_time - last_alert_time > COOLDOWN_SECONDS:

                last_alert_time = current_time

                snapshot_name = f"intruder_{uuid.uuid4()}.jpg"

                snapshot_path = os.path.join(
                    SNAPSHOT_DIR,
                    snapshot_name
                )

                cv2.imwrite(snapshot_path, frame)

                print("\n" + "=" * 50)
                print("[ALERT] 🚨 INTRUDER DETECTED")
                print(f"[ALERT] Snapshot saved : {snapshot_path}")
                print("=" * 50)

                # Save alert in database
                save_alert_to_db(snapshot_path)

                # Send Email Alert
                print("[EMAIL] Sending email alert...")

                send_intruder_alert(snapshot_path)

                # Windows beep
                try:

                    winsound.Beep(1000, 500)

                except:

                    pass

            else:

                remaining = int(
                    COOLDOWN_SECONDS -
                    (current_time - last_alert_time)
                )

                print(
                    f"[COOLDOWN] Next alert in {remaining} second(s)",
                    end="\r"
                )

        # --------------------------------------------------
        # Draw detections
        # --------------------------------------------------

        frame = draw_boxes(
            frame,
            boxes,
            labels
        )

        # Show member count
        cv2.putText(
            frame,
            f"Members : {len(members_cache)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            "Press Q to Quit",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "HomeGuard AI - Intruder Detection",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):

            break

    # --------------------------------------------------
    # Cleanup
    # --------------------------------------------------

    cap.release()

    cv2.destroyAllWindows()

    print("\n[ENGINE] Recognition engine stopped successfully.")


# --------------------------------------------------
# Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    main()