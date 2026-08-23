from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from auth import get_current_user
from database import get_connection
from utils.face_utils import extract_embedding
import os, json, uuid, shutil

router = APIRouter(prefix="/members", tags=["Known Members"])

PHOTOS_DIR = "photos"
os.makedirs(PHOTOS_DIR, exist_ok=True)


@router.post("/register")
async def register_member(
    name: str = Form(...),
    relation: str = Form(...),
    photo: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    # Save uploaded photo
    ext = photo.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}_{name.replace(' ', '_')}.{ext}"
    photo_path = os.path.join(PHOTOS_DIR, filename)

    with open(photo_path, "wb") as f:
        shutil.copyfileobj(photo.file, f)

    # Extract face embedding
    embedding = extract_embedding(photo_path)
    if embedding is None:
        os.remove(photo_path)
        raise HTTPException(status_code=400, detail="No face detected in the uploaded photo. Please use a clear face image.")

    # Save to DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO known_members (name, relation, photo_path, face_embedding) VALUES (%s, %s, %s, %s)",
        (name, relation, photo_path, json.dumps(embedding))
    )
    conn.commit()
    cursor.close()
    conn.close()

    return {"message": f"'{name}' registered successfully as a known member."}


@router.get("/")
def get_all_members(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, relation, photo_path, registered_at FROM known_members ORDER BY registered_at DESC")
    members = cursor.fetchall()
    cursor.close()
    conn.close()
    return members


@router.delete("/{member_id}")
def delete_member(member_id: int, current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM known_members WHERE id = %s", (member_id,))
    member = cursor.fetchone()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Delete photo file
    if os.path.exists(member["photo_path"]):
        os.remove(member["photo_path"])

    cursor.execute("DELETE FROM known_members WHERE id = %s", (member_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return {"message": f"Member deleted successfully."}
