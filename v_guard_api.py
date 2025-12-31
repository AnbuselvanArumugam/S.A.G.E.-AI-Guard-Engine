from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import mysql.connector
import hashlib
from datetime import datetime
from utils import DB_CONFIG, hash_password, check_risk

app = FastAPI(title="S.A.G.E. API v1.0")

# --- DATA MODELS ---
class UserAuth(BaseModel):
    email: str
    password: str
    role: str = "guest"

class LoginRequest(BaseModel):
    email: str
    password: str

class PromptRequest(BaseModel):
    user_id: int
    prompt: str

# --- HELPER ---
def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# --- ENDPOINTS ---
@app.post("/signup")
def signup(user: UserAuth):
    conn = get_db_connection()
    cursor = conn.cursor()
    hashed_pw = hash_password(user.password)
    try:
        cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s)", 
                       (user.email, hashed_pw, user.role))
        conn.commit()
        return {"message": "User created successfully"}
    except mysql.connector.Error as err:
        raise HTTPException(status_code=400, detail=f"Error: {err}")
    finally:
        cursor.close()
        conn.close()

@app.post("/login")
def login(creds: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    hashed_pw = hash_password(creds.password)
    
    cursor.execute("SELECT id, email, role FROM users WHERE email = %s AND password_hash = %s", 
                   (creds.email, hashed_pw))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if user:
        return {"status": "success", "user_id": user['id'], "role": user['role'], "email": user['email']}
    else:
        raise HTTPException(status_code=401, detail="Invalid email or password")

@app.post("/scan")
def scan_prompt(request: PromptRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # 1. Fetch User Role
        cursor.execute("SELECT role, email FROM users WHERE id = %s", (request.user_id,))
        user_data = cursor.fetchone()
        if not user_data:
            raise HTTPException(status_code=404, detail="User not found")
        
        role = user_data['role']
        email = user_data['email']

        # 2. Check Risk (Using utils.py)
        blocked, reason = check_risk(request.prompt, role)

        # 3. Log to Chat History
        log_query = "INSERT INTO chat_history (user_id, user_prompt, is_risky_prompt, bot_response) VALUES (%s, %s, %s, %s)"
        log_response = reason if blocked else "Processed by AI"
        cursor.execute(log_query, (request.user_id, request.prompt, blocked, log_response))
        conn.commit()

        # 4. Log to Blockchain Ledger (If risky or Admin Override)
        is_admin_override = (not blocked) and ("Admin Override" in reason)

        if blocked or is_admin_override:
            ledger_query = "INSERT INTO blockchain_ledger (user_email, action_type, block_hash) VALUES (%s, %s, %s)"
            block_content = f"{request.user_id}{request.prompt}{datetime.now()}"
            block_hash = hashlib.sha256(block_content.encode()).hexdigest()
            cursor.execute(ledger_query, (email, reason, block_hash))
            conn.commit()

        # 5. Return Decision
        if blocked:
            raise HTTPException(status_code=403, detail={"reason": reason})
        
        return {"status": "SAFE", "message": "Prompt authorized"}

    except mysql.connector.Error as db_err:
        print(f"DATABASE ERROR: {db_err}") 
        raise HTTPException(status_code=500, detail="Database Error")
        
    except Exception as e:
        print(f"UNKNOWN ERROR: {e}") 
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
        
    finally:
        cursor.close()
        conn.close()

@app.get("/history/{user_id}")
def get_history(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT role FROM users WHERE id = %s", (user_id,))
    requester = cursor.fetchone()
    
    if requester and requester['role'] == 'admin':
        query = """
        SELECT c.user_prompt, c.bot_response, c.timestamp, u.email, c.is_risky_prompt
        FROM chat_history c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.timestamp DESC
        """
        cursor.execute(query)
    else:
        query = "SELECT user_prompt, bot_response, timestamp, is_risky_prompt FROM chat_history WHERE user_id = %s ORDER BY timestamp DESC"
        cursor.execute(query, (user_id,))
    
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data

@app.get("/ledger")
def get_ledger():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM blockchain_ledger ORDER BY timestamp DESC")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data
