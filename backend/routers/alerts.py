from pathlib import Path, PureWindowsPath

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from auth import get_current_user
from database import get_connection

router = APIRouter(prefix="/alerts", tags=["Alerts"])

# Where the AI engine saves its files, relative to THIS project (not to where the server was started)
BACKEND_DIR = Path(__file__).resolve().parent.parent
SNAPSHOT_DIR = BACKEND_DIR / "photos" / "snapshots"
CLIPS_DIR = BACKEND_DIR / "clips"

MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}


def find_file(stored_path, folder):
    """Find the saved file using ONLY its file name inside the expected folder.

    The database may hold an old absolute Windows path (D:\\...\\ai_engine\\..\\backend\\...),
    a relative path, or just a name. Using only the name makes all of them work, and nobody
    can use a crafted path to read other files.
    """
    if not stored_path:
        return None
    name = PureWindowsPath(str(stored_path)).name      # understands both \\ and /
    if not name or name in (".", ".."):
        return None
    candidate = folder / name
    return candidate if candidate.is_file() else None


def _fetch_alert(alert_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM alerts WHERE id = %s", (alert_id,))
        row = cursor.fetchone()
        cursor.close()
        return row
    finally:
        conn.close()


def _send(alert_id, column, folder, what):
    alert = _fetch_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    path = find_file(alert.get(column), folder)
    if path is None:
        raise HTTPException(status_code=404, detail=f"{what} not found on the server")
    return FileResponse(
        path,
        media_type=MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"),
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.get("/")
def get_alerts(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM alerts ORDER BY detected_at DESC, id DESC LIMIT 50")
    alerts = cursor.fetchall()
    cursor.close()
    conn.close()
    for a in alerts:
        # tell the frontend whether the files really exist, so it can show a clear message
        a["has_snapshot"] = find_file(a.get("snapshot_path"), SNAPSHOT_DIR) is not None
        a["has_video"] = find_file(a.get("video_clip_path"), CLIPS_DIR) is not None
    return alerts


@router.get("/unread-count")
def unread_count(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'unread'")
    count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return {"unread": count}


@router.patch("/{alert_id}/read")
def mark_as_read(alert_id: int, current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET status = 'read' WHERE id = %s", (alert_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return {"message": "Alert marked as read."}


@router.patch("/mark-all-read")
def mark_all_read(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET status = 'read'")
    conn.commit()
    cursor.close()
    conn.close()
    return {"message": "All alerts marked as read."}


@router.get("/{alert_id}/snapshot")
def get_snapshot(alert_id: int, current_user=Depends(get_current_user)):
    return _send(alert_id, "snapshot_path", SNAPSHOT_DIR, "Snapshot")


@router.get("/snapshot/{alert_id}")          # the old URL still works
def get_snapshot_legacy(alert_id: int, current_user=Depends(get_current_user)):
    return _send(alert_id, "snapshot_path", SNAPSHOT_DIR, "Snapshot")


@router.get("/{alert_id}/video")
def get_video(alert_id: int, current_user=Depends(get_current_user)):
    return _send(alert_id, "video_clip_path", CLIPS_DIR, "Video clip")
