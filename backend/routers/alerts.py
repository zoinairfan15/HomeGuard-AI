from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from auth import get_current_user
from database import get_connection
import os

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/")
def get_alerts(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM alerts ORDER BY detected_at DESC LIMIT 50")
    alerts = cursor.fetchall()
    cursor.close()
    conn.close()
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


@router.get("/snapshot/{alert_id}")
def get_snapshot(alert_id: int, current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT snapshot_path FROM alerts WHERE id = %s", (alert_id,))
    alert = cursor.fetchone()
    cursor.close()
    conn.close()
    if not alert or not os.path.exists(alert["snapshot_path"]):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return FileResponse(alert["snapshot_path"])
