
import os
import json
from datetime import datetime

from database import get_connection
from utils.face_utils import extract_embedding


def main():
    conn = get_connection()

    if conn is None:
        raise RuntimeError("Could not connect to MySQL.")

    cursor = conn.cursor(dictionary=True)
    backend_dir = os.path.dirname(os.path.abspath(__file__))

    try:
        # Create timestamped backups before changing anything.
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        backup_embeddings = f"member_embeddings_backup_{stamp}"
        backup_members = f"known_members_backup_{stamp}"

        cursor.execute(
            f"CREATE TABLE `{backup_embeddings}` LIKE member_embeddings"
        )
        cursor.execute(
            f"INSERT INTO `{backup_embeddings}` SELECT * FROM member_embeddings"
        )

        cursor.execute(
            f"CREATE TABLE `{backup_members}` LIKE known_members"
        )
        cursor.execute(
            f"INSERT INTO `{backup_members}` SELECT * FROM known_members"
        )

        conn.commit()

        print("[BACKUP] Database backups created.")

        cursor.execute("""
            SELECT
                me.id,
                me.member_id,
                me.photo_path,
                km.name
            FROM member_embeddings me
            JOIN known_members km
                ON me.member_id = km.id
            ORDER BY me.member_id, me.id
        """)

        records = cursor.fetchall()

        if not records:
            print("[INFO] No registered member embeddings found.")
            return

        members = {}

        for record in records:
            members.setdefault(record["member_id"], []).append(record)

        for member_id, photos in members.items():

            member_name = photos[0]["name"]
            print(f"\n[PROCESSING] {member_name}")

            new_embeddings = []
            failed = False

            for photo in photos:

                photo_path = photo["photo_path"]

                if not os.path.isabs(photo_path):
                    photo_path = os.path.join(
                        backend_dir,
                        photo_path
                    )

                if not os.path.exists(photo_path):
                    print(f"[ERROR] Photo not found: {photo_path}")
                    failed = True
                    break

                embedding = extract_embedding(photo_path)

                if embedding is None or len(embedding) != 512:
                    print(f"[ERROR] Embedding failed: {photo_path}")
                    failed = True
                    break

                new_embeddings.append(
                    (photo["id"], embedding)
                )

            # Never partially update a member.
            if failed or len(new_embeddings) != len(photos):
                print(
                    f"[SKIPPED] {member_name}: "
                    "existing embeddings preserved."
                )
                continue

            try:
                for embedding_id, embedding in new_embeddings:
                    cursor.execute("""
                        UPDATE member_embeddings
                        SET face_embedding = %s
                        WHERE id = %s
                    """, (
                        json.dumps(embedding),
                        embedding_id
                    ))

                cursor.execute("""
                    UPDATE known_members
                    SET face_embedding = %s
                    WHERE id = %s
                """, (
                    json.dumps(new_embeddings[0][1]),
                    member_id
                ))

                conn.commit()

                print(
                    f"[SUCCESS] {member_name}: "
                    f"{len(new_embeddings)} embeddings updated."
                )

            except Exception:
                conn.rollback()
                raise

        print("\n[DONE] Embedding regeneration finished.")

    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Regeneration failed: {e}")
        raise

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
