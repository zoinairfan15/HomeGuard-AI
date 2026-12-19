
import json
import os

from database import get_connection
from utils.face_utils import extract_embedding


def migrate_arcface():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        if conn is None:
            raise Exception("Could not connect to MySQL database.")
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        # Fetch existing embedding records and their saved photos.
        cursor.execute("""
            SELECT
                me.id AS embedding_id,
                me.member_id,
                me.photo_path,
                km.name
            FROM member_embeddings me
            JOIN known_members km ON km.id = me.member_id
            ORDER BY me.member_id, me.id
        """)

        records = cursor.fetchall()

        if not records:
            raise Exception("No embedding records found.")

        updated_members = {}

        for record in records:
            photo_path = record["photo_path"]

            if not photo_path:
                raise Exception(
                    f"Missing photo path for embedding {record['embedding_id']}"
                )

            # Resolve relative photo paths from the backend directory.
    

            backend_dir = os.path.dirname(os.path.abspath(__file__))
            full_path = os.path.abspath(os.path.join(backend_dir, photo_path))
            if not os.path.exists(full_path):
                raise Exception(f"Photo not found: {full_path}")

            print(
                f"Processing {record['name']} "
                f"(embedding ID: {record['embedding_id']})"
            )

            embedding = extract_embedding(full_path)

            if embedding is None or len(embedding) != 512:
                raise Exception(
                    f"ArcFace extraction failed for embedding "
                    f"{record['embedding_id']}"
                )

            embedding_json = json.dumps(embedding)

            cursor.execute("""
                UPDATE member_embeddings
                SET face_embedding = %s
                WHERE id = %s
            """, (embedding_json, record["embedding_id"]))

            # Keep the first embedding for each member.
            if record["member_id"] not in updated_members:
                updated_members[record["member_id"]] = embedding_json

        # Update backward-compatible embedding in known_members.
        for member_id, embedding_json in updated_members.items():
            cursor.execute("""
                UPDATE known_members
                SET face_embedding = %s
                WHERE id = %s
            """, (embedding_json, member_id))

        conn.commit()

        print("\nSUCCESS: ArcFace migration completed.")
        print(f"Updated embedding records: {len(records)}")
        print(f"Updated member records: {len(updated_members)}")

    except Exception as e:
        if conn:
            conn.rollback()

        print("\nMIGRATION FAILED.")
        print("All database changes were rolled back.")
        print("Reason:", e)

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


if __name__ == "__main__":
    migrate_arcface()
