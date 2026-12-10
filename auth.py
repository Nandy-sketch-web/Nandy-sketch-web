
import sqlite3
import hashlib
import secrets

DB_NAME = "water_quality.db"


# =====================================
# 1. CONNECT TO DATABASE
# =====================================

def get_connection():
    return sqlite3.connect(DB_NAME)


# =====================================
# 2. CREATE USERS TABLE
# =====================================

def init_db():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# =====================================
# 3. HASH PASSWORD
# =====================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200000
    ).hex()

    return salt, password_hash


# =====================================
# 4. REGISTER USER
# =====================================

def register_user(username, email, password):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        salt, password_hash = hash_password(password)

        cursor.execute("""
            INSERT INTO users
            (username, email, salt, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            username,
            email,
            salt,
            password_hash,
            "user"
        ))

        conn.commit()
        return True, "Registration successful!"

    except sqlite3.IntegrityError:
        return False, "Username or email already exists."

    finally:
        conn.close()


# =====================================
# 5. VERIFY USER LOGIN
# =====================================

def authenticate_user(username, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, email, salt, password_hash, role
        FROM users
        WHERE username = ?
    """, (username,))

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return None

    user_id, name, email, salt, stored_hash, role = user

    _, entered_hash = hash_password(password, salt)

    if secrets.compare_digest(entered_hash, stored_hash):

        return {
            "id": user_id,
            "username": name,
            "email": email,
            "role": role
        }

    return None


# =====================================
# 6. GET ALL REGISTERED USERS
# =====================================

def get_all_users():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, email, role, created_at
        FROM users
        ORDER BY created_at DESC
    """)

    users = cursor.fetchall()

    conn.close()

    return users
