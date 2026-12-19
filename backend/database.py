
import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, "..", ".env"))


def get_connection():
    """Create and return a MySQL database connection."""
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "intruder_detection")
        )
    except Error as e:
        print(f"[DB ERROR] Connection failed: {e}")
        return None


def init_db():
    """Create all required tables if they do not already exist."""

    conn = get_connection()

    if conn is None:
        raise RuntimeError("Could not connect to MySQL database.")

    cursor = None

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role ENUM('admin', 'viewer') DEFAULT 'admin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS known_members (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                relation VARCHAR(50),
                photo_path VARCHAR(255),
                face_embedding JSON,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS member_embeddings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                member_id INT NOT NULL,
                photo_path VARCHAR(255) NOT NULL,
                face_embedding JSON NOT NULL,
                angle VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_member_embeddings_member
                    FOREIGN KEY (member_id)
                    REFERENCES known_members(id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                label VARCHAR(50) DEFAULT 'INTRUDER',
                snapshot_path VARCHAR(255),
                video_clip_path VARCHAR(255),
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status ENUM('unread', 'read') DEFAULT 'unread'
            )
        """)

        conn.commit()
        print("[DB] All required tables initialized successfully.")

    except Error as e:
        conn.rollback()
        print(f"[DB ERROR] Table initialization failed: {e}")
        raise

    finally:
        if cursor:
            cursor.close()
        conn.close()
