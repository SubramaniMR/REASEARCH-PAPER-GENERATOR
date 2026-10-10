import sqlite3
import os
import re
import bcrypt

DATABASE_PATH = os.environ.get('DATABASE_PATH', os.path.join(os.path.dirname(__file__), 'researchgenie.db'))

def get_db_connection():
    """Create and return a database connection with dict-like row access."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables if they do not exist, and perform non-destructive schema migrations."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL COLLATE NOCASE,
            email TEXT UNIQUE NOT NULL COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Generated papers table (tracks history for users with originality scores)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS generated_papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            author1 TEXT NOT NULL,
            author2 TEXT,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            paper_data TEXT NOT NULL,
            similarity_score REAL,
            originality_status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Check for existing table schema migrations (add columns if missing)
    cursor.execute("PRAGMA table_info(generated_papers)")
    columns = [row[1] for row in cursor.fetchall()]
    if "similarity_score" not in columns:
        cursor.execute("ALTER TABLE generated_papers ADD COLUMN similarity_score REAL")
    if "originality_status" not in columns:
        cursor.execute("ALTER TABLE generated_papers ADD COLUMN originality_status TEXT")

    conn.commit()
    conn.close()

def validate_email(email: str) -> bool:
    """Validate email format using regex."""
    pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return bool(re.match(pattern, email.strip()))

def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def check_password(password: str, hashed: str) -> bool:
    """Check a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False

def create_user(username: str, email: str, password: str):
    """
    Create a new user.
    Returns (user_dict, error_message)
    """
    username = username.strip()
    email = email.strip().lower()
    
    if not username or len(username) < 3:
        return None, "Username must be at least 3 characters long."
    
    if not validate_email(email):
        return None, "Please provide a valid email address."
        
    if not password or len(password) < 6:
        return None, "Password must be at least 6 characters long."
        
    pw_hash = hash_password(password)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, pw_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
        cursor.execute("SELECT id, username, email, created_at FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        user_dict = dict(user_row)
        return user_dict, None
    except sqlite3.IntegrityError as e:
        error_msg = str(e).lower()
        if "users.username" in error_msg or "unique constraint failed: users.username" in error_msg:
            return None, "Username is already taken. Please choose another."
        elif "users.email" in error_msg or "unique constraint failed: users.email" in error_msg:
            return None, "An account with this email already exists."
        else:
            return None, "Username or email is already registered."
    except Exception as e:
        return None, f"Database error: {str(e)}"
    finally:
        conn.close()

def authenticate_user(identifier: str, password: str):
    """
    Authenticate user by username or email.
    Returns (user_dict, error_message)
    """
    identifier = identifier.strip()
    if not identifier or not password:
        return None, "Please enter both credentials and password."
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT * FROM users WHERE username = ? OR email = ? COLLATE NOCASE",
            (identifier, identifier.lower())
        )
        user_row = cursor.fetchone()
        if not user_row:
            return None, "Invalid username/email or password."
            
        user = dict(user_row)
        if not check_password(password, user['password_hash']):
            return None, "Invalid username/email or password."
            
        # Return user without sensitive password hash
        return {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "created_at": user["created_at"]
        }, None
    finally:
        conn.close()

def get_user_by_id(user_id: int):
    """Fetch user by id."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, username, email, created_at FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def save_generated_paper(user_id, author1, author2, subject, topic, paper_data_json, similarity_score=None, originality_status=None):
    """Optionally persist generated papers with initial or updated originality scores."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO generated_papers (user_id, author1, author2, subject, topic, paper_data, similarity_score, originality_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, author1, author2, subject, topic, paper_data_json, similarity_score, originality_status)
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        return None
    finally:
        conn.close()

def update_paper_originality(paper_id: int, similarity_score: float, originality_status: str):
    """Update similarity score and originality status for a saved paper."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """UPDATE generated_papers 
               SET similarity_score = ?, originality_status = ? 
               WHERE id = ?""",
            (similarity_score, originality_status, paper_id)
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        return False
    finally:
        conn.close()

def get_paper_by_id(paper_id: int):
    """Fetch single generated paper record by id."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM generated_papers WHERE id = ?", (paper_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_corpus_papers(exclude_id: int = None):
    """Fetch all saved papers for plagiarism corpus comparison."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if exclude_id:
            cursor.execute("SELECT id, topic, subject, paper_data, similarity_score, originality_status FROM generated_papers WHERE id != ?", (exclude_id,))
        else:
            cursor.execute("SELECT id, topic, subject, paper_data, similarity_score, originality_status FROM generated_papers")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

