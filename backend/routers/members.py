from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import List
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
    photos: List[UploadFile] = File(...),  # multiple photos
    current_user=Depends(get_current_user)
):
    if not photos or len(photos) == 0:
        raise HTTPException(status_code=400, detail="At least one photo is required.")

    if len(photos) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 photos allowed.")

    # Save member to known_members table first
    conn = get_connection()
    cursor = conn.cursor()

    # Use first photo as main photo
    first_photo = photos[0]
    ext = first_photo.filename.split(".")[-1]
    main_filename = f"{uuid.uuid4()}_{name.replace(' ', '_')}_main.{ext}"
    main_photo_path = os.path.join(PHOTOS_DIR, main_filename)

    first_photo.file.seek(0)
    with open(main_photo_path, "wb") as f:
        shutil.copyfileobj(first_photo.file, f)

    # Insert member record
    cursor.execute(
        "INSERT INTO known_members (name, relation, photo_path) VALUES (%s, %s, %s)",
        (name, relation, main_photo_path)
    )
    conn.commit()
    member_id = cursor.lastrowid

    # Process each photo and save embeddings
    successful = 0
    failed = 0
    angles = ["Front", "Left", "Right", "Up", "Down",
              "Angle 6", "Angle 7", "Angle 8", "Angle 9", "Angle 10"]

    for i, photo in enumerate(photos):
        try:
            # Save photo file
            ext = photo.filename.split(".")[-1]
            filename = f"{uuid.uuid4()}_{name.replace(' ', '_')}_angle{i+1}.{ext}"
            photo_path = os.path.join(PHOTOS_DIR, filename)

            photo.file.seek(0)
            with open(photo_path, "wb") as f:
                shutil.copyfileobj(photo.file, f)

            # Extract face embedding
            embedding = extract_embedding(photo_path, require_frontal=True)

            if embedding is None:
                os.remove(photo_path)
                failed += 1
                print(f"[FACE] Photo {i+1} for {name} rejected: no clear, front-facing face")
                continue

            # Save embedding to member_embeddings table
            angle_label = angles[i] if i < len(angles) else f"Angle {i+1}"
            cursor.execute(
                "INSERT INTO member_embeddings "
                "(member_id, photo_path, face_embedding, angle) "
                "VALUES (%s, %s, %s, %s)",
                (member_id, photo_path, json.dumps(embedding), angle_label)
            )
            conn.commit()
            successful += 1
            print(f"[FACE] ✅ Embedding saved for {name} — {angle_label}")

        except Exception as e:
            failed += 1
            print(f"[FACE] Error processing photo {i+1}: {e}")

    # Update first embedding in known_members for backward compatibility
    cursor.execute(
        "SELECT face_embedding FROM member_embeddings "
        "WHERE member_id = %s LIMIT 1",
        (member_id,)
    )
    first_emb = cursor.fetchone()
    if first_emb:
        cursor.execute(
            "UPDATE known_members SET face_embedding = %s WHERE id = %s",
            (first_emb[0], member_id)
        )
        conn.commit()

    cursor.close()
    conn.close()

    if successful == 0:
        # Delete member if no faces detected at all
        conn2 = get_connection()
        c2 = conn2.cursor()
        c2.execute("DELETE FROM known_members WHERE id = %s", (member_id,))
        conn2.commit()
        c2.close()
        conn2.close()
        raise HTTPException(
            status_code=400,
            detail="No faces detected in any photo. Please upload clear face photos."
        )

    return {
        "message": f"'{name}' registered successfully!",
        "total_photos": len(photos),
        "successful_embeddings": successful,
        "failed": failed
    }


@router.get("/")
def get_all_members(current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            km.id, km.name, km.relation, km.photo_path, km.registered_at,
            COUNT(me.id) as total_angles
        FROM known_members km
        LEFT JOIN member_embeddings me ON km.id = me.member_id
        GROUP BY km.id
        ORDER BY km.registered_at DESC
    """)
    members = cursor.fetchall()
    cursor.close()
    conn.close()
    return members


@router.get("/{member_id}/embeddings")
def get_member_embeddings(member_id: int, current_user=Depends(get_current_user)):
    """Get all angle photos for a specific member."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, photo_path, angle, created_at "
        "FROM member_embeddings WHERE member_id = %s",
        (member_id,)
    )
    embeddings = cursor.fetchall()
    cursor.close()
    conn.close()
    return embeddings


@router.delete("/{member_id}")
def delete_member(member_id: int, current_user=Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get all photos to delete
    cursor.execute(
        "SELECT photo_path FROM member_embeddings WHERE member_id = %s",
        (member_id,)
    )
    angle_photos = cursor.fetchall()

    cursor.execute(
        "SELECT photo_path FROM known_members WHERE id = %s",
        (member_id,)
    )
    member = cursor.fetchone()

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Delete all angle photos from disk
    for ap in angle_photos:
        if ap["photo_path"] and os.path.exists(ap["photo_path"]):
            os.remove(ap["photo_path"])

    # Delete main photo
    if member["photo_path"] and os.path.exists(member["photo_path"]):
        os.remove(member["photo_path"])

    # Delete from DB (embeddings deleted by CASCADE)
    cursor.execute("DELETE FROM known_members WHERE id = %s", (member_id,))
    conn.commit()
    cursor.close()
    conn.close()

    return {"message": "Member and all their photos deleted successfully."}