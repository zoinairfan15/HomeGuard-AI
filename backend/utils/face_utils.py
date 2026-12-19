
import cv2
import numpy as np
import json
import os
from scipy.spatial.distance import cosine

MODEL_NAME = "ArcFace"

# Keep recognition unverified until matching is properly tested.
THRESHOLD = 0.50

# YuNet model
MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "models",
    "face_detection_yunet_2023mar.onnx"
)

MODEL_PATH = os.path.abspath(MODEL_PATH)

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"YuNet model not found: {MODEL_PATH}")

FACE_DETECTOR = cv2.FaceDetectorYN.create(
    MODEL_PATH,
    "",
    (320, 320),
    0.8,
    0.3,
    5000
)



# ---- face-quality settings -------------------------------------------------
MAX_DETECT_SIDE = 640      # YuNet misses faces in big images, so detect on a downscaled copy
MIN_SCORE = 0.90           # detector confidence
MIN_FACE_PIXELS = 70       # face width in the ORIGINAL image
FRONTAL_RANGE = (0.30, 0.70)   # nose position between the eyes; ~0.5 = facing the camera

REFERENCE = np.array([
    [38.2946, 51.6963],
    [73.5318, 51.5014],
    [56.0252, 71.7366],
    [41.5493, 92.3655],
    [70.7299, 92.2041]
], dtype=np.float32)


def detect_face(image, require_frontal=False):
    """Detect and align the largest face. With require_frontal=True, return None
    unless the face is large, confident and looking at the camera."""

    if image is None or image.size == 0:
        return None

    height, width = image.shape[:2]
    scale = min(1.0, MAX_DETECT_SIDE / max(height, width))
    if scale < 1.0:
        small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    else:
        small = image

    small_h, small_w = small.shape[:2]
    FACE_DETECTOR.setInputSize((small_w, small_h))
    _, faces = FACE_DETECTOR.detect(small)

    if faces is None or len(faces) == 0:
        return None

    face = max(faces, key=lambda f: f[2] * f[3])

    if require_frontal:
        face_width = float(face[2]) / scale
        eye_span = face[6] - face[4]          # YuNet: right eye x (image left), left eye x
        if face[14] < MIN_SCORE or face_width < MIN_FACE_PIXELS or eye_span <= 0:
            return None
        nose_ratio = float((face[8] - face[4]) / eye_span)
        if not (FRONTAL_RANGE[0] <= nose_ratio <= FRONTAL_RANGE[1]):
            return None

    # YuNet landmark order: right eye, left eye, nose, right mouth, left mouth.
    # Landmarks were found on the small copy, so scale them back to the original image.
    landmarks = np.array([
        face[4:6], face[6:8], face[8:10], face[10:12], face[12:14]
    ], dtype=np.float32) / scale

    matrix, _ = cv2.estimateAffinePartial2D(landmarks, REFERENCE, method=cv2.LMEDS)
    if matrix is None:
        return None

    return cv2.warpAffine(
        image, matrix, (112, 112),
        flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    )


def extract_embedding(image_input, require_frontal=False):
    """Generate a 512-dimensional ArcFace embedding."""

    try:
        if isinstance(image_input, str):
            image = cv2.imread(image_input)
        else:
            image = image_input

        if image is None:
            print("[FACE] Could not load image.")
            return None

        face_crop = detect_face(image, require_frontal)

        if face_crop is None:
            return None

        from deepface import DeepFace

        result = DeepFace.represent(
            img_path=face_crop,
            model_name=MODEL_NAME,
            detector_backend="skip",
            enforce_detection=False,
            align=False,
        )

        if not result:
            return None

        embedding = result[0]["embedding"]

        if len(embedding) != 512:
            print("[FACE] Invalid embedding dimensions.")
            return None

        return embedding

    except Exception as e:
        print(f"[FACE] Embedding failed: {e}")
        return None


def get_all_embeddings_from_db():
    """Fetch registered member embeddings from MySQL."""

    from database import get_connection

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT me.face_embedding, km.name, km.id AS member_id
            FROM member_embeddings me
            JOIN known_members km ON me.member_id = km.id
            WHERE me.face_embedding IS NOT NULL
        """)

        rows = cursor.fetchall()
        for row in rows:
            if isinstance(row["face_embedding"], str):
                row["face_embedding"] = json.loads(row["face_embedding"])
        return rows

    except Exception as e:
        print(f"[DB] Error fetching embeddings: {e}")
        return []

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def identify_face(live_embedding, members):
    """Compare a live ArcFace embedding with every stored one.

    Returns (label, best_distance). label is a member name, "INTRUDER",
    or "UNVERIFIED" when the embedding cannot be compared."""

    if live_embedding is None or len(live_embedding) != 512:
        return "UNVERIFIED", None

    live_vec = np.asarray(live_embedding, dtype=float)
    if not np.all(np.isfinite(live_vec)):
        return "UNVERIFIED", None

    best_distance = float("inf")
    best_name = None

    for member in members:
        try:
            stored_vec = member["face_embedding"]
            if isinstance(stored_vec, str):
                stored_vec = json.loads(stored_vec)
            stored_vec = np.asarray(stored_vec, dtype=float)

            if stored_vec.shape != (512,) or not np.all(np.isfinite(stored_vec)):
                continue

            distance = cosine(live_vec, stored_vec)
            if np.isfinite(distance) and distance < best_distance:
                best_distance = distance
                best_name = member["name"]
        except Exception as e:
            print(f"[FACE] Compare error: {e}")

    if best_name is None:
        return "UNVERIFIED", None

    if best_distance <= THRESHOLD:
        return best_name, best_distance
    return "INTRUDER", best_distance
