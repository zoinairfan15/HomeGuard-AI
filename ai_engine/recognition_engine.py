"""
Main AI Recognition Engine with Video Summarization
Command: python ai_engine/recognition_engine.py
"""

import cv2
import sys
import os
import json
import uuid
import time
import threading
import subprocess
import numpy as np

try:
    import winsound
except ImportError:      # not Windows
    winsound = None

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from database import get_connection
from utils.face_utils import (
    extract_embedding,
    identify_face,
    get_all_embeddings_from_db
)
from utils.email_alert import send_intruder_alert
from ai_engine.yolo_detector import detect_persons, draw_boxes
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# ── Config ────────────────────────────────────────────────────────────────────
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
SNAPSHOT_DIR = os.path.join(BACKEND_DIR, "photos", "snapshots")
CLIPS_DIR = os.path.join(BACKEND_DIR, "clips")
os.makedirs(SNAPSHOT_DIR, exist_ok=True)
os.makedirs(CLIPS_DIR, exist_ok=True)

CAMERA_SOURCE     = int(os.getenv("CAMERA_SOURCE", 0))
COOLDOWN_SECONDS  = 30
CLIP_DURATION     = 10   # seconds to record per intruder event
FPS               = 20
CONFIRM_CYCLES    = 3    # intruder must be seen this many checks in a row before an alert


# ── Database ──────────────────────────────────────────────────────────────────

def get_known_members():
    try:
        members = get_all_embeddings_from_db()

        for member in members:
            embedding = member["face_embedding"]

            if isinstance(embedding, str):
                member["face_embedding"] = json.loads(embedding)

        return members

    except Exception as e:
        print(f"[DB ERROR] {e}")
        return []

def _db_write(sql, params):
    """Run one INSERT/UPDATE. Returns the new row id (INSERT) or True (UPDATE); None on failure."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid or True
    except Exception as e:
        print(f"[DB ERROR] {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def create_alert(snapshot_name):
    """Save the alert row immediately. Paths are stored relative to the backend folder."""
    snapshot_rel = f"photos/snapshots/{snapshot_name}" if snapshot_name else None
    alert_id = _db_write(
        "INSERT INTO alerts (label, snapshot_path, video_clip_path, status) "
        "VALUES (%s, %s, %s, %s)",
        ("INTRUDER", snapshot_rel, None, "unread")
    )
    if alert_id:
        print(f"[DB] Alert #{alert_id} saved in the database.")
    else:
        print("[DB] The alert was NOT saved. Read the [DB ERROR] line above.")
        return None
    return alert_id


def attach_clip(alert_id, clip_name):
    """Add the finished video clip to an alert that already exists."""
    ok = _db_write(
        "UPDATE alerts SET video_clip_path = %s WHERE id = %s",
        (f"clips/{clip_name}", alert_id)
    )
    if ok:
        print(f"[DB] Alert #{alert_id} updated with the video clip.")
    else:
        print(f"[DB] Could not add the clip to alert #{alert_id}.")


# ── Video Recorder ────────────────────────────────────────────────────────────

# Browsers can only play H.264 (.mp4) or VP8/VP9 (.webm). The old "mp4v" format shows a
# black 0:00 player, so it is only the last resort (and is converted afterwards if possible).
VIDEO_FORMATS = [("avc1", ".mp4"), ("VP80", ".webm"), ("mp4v", ".mp4")]


class VideoRecorder:
    """Records frames supplied by the main camera loop, at a steady frame rate."""

    def __init__(self, base_path, duration=10, fps=20):
        self.base_path = base_path          # file name WITHOUT extension
        self.duration = duration
        self.fps = fps
        self.clip_path = None
        self.codec = None
        self.writer = None
        self.start_time = None
        self.written = 0
        self.recording = False

    def start(self, frame):
        if self.recording:
            return False

        height, width = frame.shape[:2]

        for codec, extension in VIDEO_FORMATS:
            path = self.base_path + extension
            writer = cv2.VideoWriter(
                path, cv2.VideoWriter_fourcc(*codec), self.fps, (width, height)
            )
            if writer.isOpened():
                self.writer, self.clip_path, self.codec = writer, path, codec
                self.start_time = time.time()
                self.written = 0
                self.recording = True
                print(f"[VIDEO] Recording started ({codec}) → {os.path.basename(path)}")
                return True
            writer.release()
            if os.path.exists(path):
                os.remove(path)

        print("[VIDEO] Could not create a video file with any encoder.")
        return False

    def write(self, frame):
        """Add the newest camera frame. Returns True when the clip is complete."""
        if not self.recording:
            return False

        elapsed = time.time() - self.start_time
        # write as many frames as the clip time requires (repeat a frame if the camera loop
        # was busy), so the clip is really `duration` seconds long
        target = int(elapsed * self.fps) + 1
        while self.written < target:
            self.writer.write(frame)
            self.written += 1

        if elapsed >= self.duration:
            self.stop()
            return True
        return False

    def stop(self):
        if self.writer:
            self.writer.release()
            self.writer = None
        self.recording = False


# ── Video Summarizer ──────────────────────────────────────────────────────────

def summarize_clip(clip_path, summary_path, sample_every=30):
    """Build a picture grid of key frames from the clip (one frame every N frames)."""
    cap = cv2.VideoCapture(clip_path)
    if not cap.isOpened():
        print("[SUMMARY] Could not open the clip for the summary.")
        return

    frames = []
    index = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if index % sample_every == 0:
            frames.append(cv2.resize(frame, (320, 240)))
        index += 1
    cap.release()

    if not frames:
        print("[SUMMARY] No frames extracted.")
        return

    cols = min(3, len(frames))
    rows = (len(frames) + cols - 1) // cols
    h, w = 240, 320
    grid = np.full((rows * h, cols * w, 3), 255, dtype=np.uint8)

    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        grid[r * h:(r + 1) * h, c * w:(c + 1) * w] = f
        cv2.putText(grid, f"Frame {i + 1}", (c * w + 8, r * h + 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    cv2.imwrite(summary_path, grid)
    print(f"[SUMMARY] Summary image saved → {os.path.basename(summary_path)}")


def to_h264(source, target):
    """Convert a clip to H.264 with ffmpeg (from the imageio-ffmpeg package). True on success."""
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        result = subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", source, "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", "-an", target],
            capture_output=True, timeout=180
        )
        return (result.returncode == 0 and os.path.exists(target)
                and os.path.getsize(target) > 0)
    except Exception:
        return False


def finish_clip(alert_id, event_id, recorder):
    """After recording: check the file, make a summary image, make it browser-playable,
    and attach it to the alert. Runs in a background thread."""
    try:
        clip_path = recorder.clip_path
        if not clip_path or not os.path.exists(clip_path) or os.path.getsize(clip_path) == 0:
            print("[VIDEO] The clip file was not created, so nothing was attached.")
            return

        summarize_clip(clip_path, os.path.join(SNAPSHOT_DIR, f"summary_{event_id}.jpg"))

        if recorder.codec == "mp4v":
            converted = clip_path + ".web.mp4"
            if to_h264(clip_path, converted):
                os.replace(converted, clip_path)
                print("[VIDEO] Converted to H.264 so browsers can play it.")
            else:
                print("[VIDEO] Saved as plain MPEG-4: the dashboard cannot play it in the browser "
                      "(you can still download it). Install the package imageio-ffmpeg to fix this.")

        size_kb = os.path.getsize(clip_path) // 1024
        print(f"[VIDEO] Clip ready: {os.path.basename(clip_path)} ({size_kb} KB)")
        if alert_id:
            attach_clip(alert_id, os.path.basename(clip_path))
    except Exception as e:
        print(f"[VIDEO] Could not finish the clip: {e}")


# ── Main Loop ─────────────────────────────────────────────────────────────────

def main():
    print("=" * 52)
    print("  HomeGuard AI — Recognition + Video Summarization")
    print("=" * 52)

    cap = cv2.VideoCapture(CAMERA_SOURCE)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open camera {CAMERA_SOURCE}")
        return

    print(f"[CAM]    Camera opened (source: {CAMERA_SOURCE})")
    print("[ENGINE] Press Q to quit\n")

    last_alert_time  = 0
    members_cache    = []
    members_refresh  = 0
    frame_count      = 0
    current_recorder = None
    recorder_info    = None
    last_boxes       = []
    last_labels      = []
    intruder_streak  = 0

    while True:
        ret, frame = cap.read()
        if not ret:
         break

        if current_recorder is not None:
            if current_recorder.write(frame):      # True = the whole clip has been recorded
                threading.Thread(
                    target=finish_clip,
                    args=(recorder_info[0], recorder_info[1], current_recorder),
                    daemon=True
                ).start()
                current_recorder = None

        frame_count += 1

        # Refresh members from DB every 30 seconds
        if time.time() - members_refresh > 30:
            members_cache   = get_known_members()
            members_refresh = time.time()
            print(f"[DB] {len(members_cache)} known members loaded.")

        # Process every 3rd frame to save CPU
        if frame_count % 5 != 0:
            # keep showing the last result so the boxes do not blink
            shown = draw_boxes(frame.copy(), last_boxes, last_labels)
            cv2.imshow("HomeGuard AI | Press Q to quit", shown)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
            continue

        # Detect persons
        boxes  = detect_persons(frame)
        labels = []

        for (x1, y1, x2, y2, conf) in boxes:
            person_crop = frame[y1:y2, x1:x2]
            if person_crop.size == 0:
                labels.append("NO CLEAR FACE")
                continue

            # only large, confident, front-facing faces are compared
            embedding = extract_embedding(person_crop, require_frontal=True)

            if not members_cache:
                label = "NO MEMBERS"
            elif embedding is None:
                label = "NO CLEAR FACE"
            else:
                label, distance = identify_face(embedding, members_cache)
                if label == "UNVERIFIED":
                    label = "NO CLEAR FACE"
                else:
                    print(f"[FACE] {label}  distance={distance:.2f}")

            labels.append(label)

        last_boxes, last_labels = boxes, labels

        # an alert needs several intruder results in a row
        if "INTRUDER" in labels:
            intruder_streak += 1
        else:
            intruder_streak = 0
        intruder_found = intruder_streak >= CONFIRM_CYCLES

        # Trigger alert with cooldown
        if intruder_found:
            now = time.time()
            if now - last_alert_time > COOLDOWN_SECONDS:
                last_alert_time = now
                intruder_streak = 0
                event_id        = str(uuid.uuid4())[:8]

                # 1. Save the snapshot and CHECK that the file really exists
                snap_name = f"intruder_{event_id}.jpg"
                snap_path = os.path.join(SNAPSHOT_DIR, snap_name)
                snapshot_ok = bool(cv2.imwrite(snap_path, frame)) and os.path.exists(snap_path)
                if snapshot_ok:
                    print(f"\n[ALERT] INTRUDER! Snapshot saved: {snap_name} "
                          f"({os.path.getsize(snap_path) // 1024} KB)")
                else:
                    print(f"\n[ALERT] INTRUDER! But the snapshot could NOT be written to {snap_path}")

                # 2. Save the alert in the database straight away
                alert_id = create_alert(snap_name if snapshot_ok else None)

                # 3. Email right away (background thread, so the camera never waits)
                threading.Thread(
                    target=send_intruder_alert,
                    args=(snap_path if snapshot_ok else None,),
                    daemon=True
                ).start()

                # 4. Start the video clip; it is attached to the alert when it is finished
                recorder = VideoRecorder(
                    os.path.join(CLIPS_DIR, f"clip_{event_id}"), CLIP_DURATION, FPS
                )
                if recorder.start(frame):
                    current_recorder = recorder
                    recorder_info = (alert_id, event_id)
                else:
                    current_recorder = None

                # 5. Beep (in a thread, so it does not freeze the video)
                if winsound is not None:
                    def _beep():
                        try:
                            winsound.Beep(1000, 500)
                        except Exception:
                            pass
                    threading.Thread(target=_beep, daemon=True).start()

            else:
                remaining = int(COOLDOWN_SECONDS - (time.time() - last_alert_time))
                print(f"[COOLDOWN] Next alert in {remaining}s", end="\r")

        # Draw boxes
        frame = draw_boxes(frame, boxes, labels)

        # Show recording indicator
        if current_recorder is not None:
            cv2.circle(frame, (30, 30), 10, (0, 0, 255), -1)
            cv2.putText(frame, "REC", (45, 38),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        # Show member count
                # Show member count
        unique_members = len(
            set(m["member_id"] for m in members_cache)
        )

        cv2.putText(
            frame,
            f"Known Members: {unique_members} | Q to quit",
            (10, frame.shape[0] - 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2
        )

        cv2.imshow("HomeGuard AI | Press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    # End of camera loop

    if current_recorder is not None:
        current_recorder.stop()
        finish_clip(recorder_info[0], recorder_info[1], current_recorder)

    cap.release()
    cv2.destroyAllWindows()
    print("\n[ENGINE] Stopped.")


if __name__ == "__main__":
    main()