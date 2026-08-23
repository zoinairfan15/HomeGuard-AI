import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    """Returns a new MySQL connection."""
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "intruder_detection")
        )
        return conn
    except Error as e:
        print(f"[DB ERROR] {e}")
        return None


def init_db():
    """Creates all required tables if they don't exist."""
    conn = get_connection()
    if not conn:
        return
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
    cursor.close()
    conn.close()
    print("[DB] Tables initialized successfully.")
