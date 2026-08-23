from deepface import DeepFace
import numpy as np
from scipy.spatial.distance import cosine
import json

MODEL_NAME = "Facenet"
THRESHOLD = 0.60   # cosine distance threshold (lower = stricter)


def extract_embedding(image_path: str):
    """Extract face embedding from an image file. Returns list or None."""
    try:
        result = DeepFace.represent(
            img_path=image_path,
            model_name=MODEL_NAME,
            enforce_detection=True
        )
        return result[0]["embedding"]
    except Exception as e:
        print(f"[FACE] Embedding extraction failed: {e}")
        return None


def identify_face(live_embedding: list, members: list) -> str:
    """
    Compare a live face embedding against all stored known members.
    Returns the matched member's name, or 'INTRUDER' if no match found.
    
    members: list of dicts with keys 'name' and 'face_embedding' (JSON string)
    """
    best_distance = float("inf")
    best_name = "INTRUDER"

    live_vec = np.array(live_embedding)

    for member in members:
        try:
            stored_vec = np.array(json.loads(member["face_embedding"]))
            distance = cosine(live_vec, stored_vec)
            print(f"[MATCH] {member['name']} -> Distance: {distance:.4f}")
            if distance < best_distance:
                best_distance = distance
                best_name = member["name"]
        except Exception as e:
            print(f"[FACE] Comparison error for {member['name']}: {e}")

    if best_distance <= THRESHOLD:
        print(f"[BEST MATCH] {best_name} | Distance = {best_distance:.4f}")
        return best_name
    return "INTRUDER"
