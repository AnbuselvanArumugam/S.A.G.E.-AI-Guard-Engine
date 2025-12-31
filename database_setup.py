import mysql.connector

# --- CONFIGURATION ---
db_config = {
    "host": "localhost",
    "user": "VQ-Guard",
    "password": "YOUR_DB_PASSWORD",
    "database": "TechSprint" # We will create this if it doesn't exist
}

def setup_database():
    # 1. Connect to MySQL Server (No DB selected yet)
    try:
        conn = mysql.connector.connect(
            host=db_config["host"],
            user=db_config["user"],
            password=db_config["password"]
        )
        cursor = conn.cursor()
        
        # 2. Create Database
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_config['database']}")
        print(f"✅ Database '{db_config['database']}' check passed.")
        
        # 3. Connect to the new Database
        conn.database = db_config["database"]
        
        # 4. Create USERS Table
        # Stores Email, Password (Hashed), and Role
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role ENUM('admin', 'guest') DEFAULT 'guest',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        print("✅ Table 'users' created.")

        # 5. Create CHAT_HISTORY Table
        # Stores the actual chats, flags, and connects to user via user_id
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            user_prompt TEXT,
            bot_response TEXT,
            is_risky_prompt BOOLEAN DEFAULT FALSE,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)
        print("✅ Table 'chat_history' created.")

        # 6. Create BLOCKCHAIN_LEDGER Table (Optional persistence)
        # Allows Admin to see the blockchain even after restarting the server
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS blockchain_ledger (
            id INT AUTO_INCREMENT PRIMARY KEY,
            block_index INT,
            user_email VARCHAR(255),
            action_type VARCHAR(50),
            block_hash VARCHAR(64),
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        print("✅ Table 'blockchain_ledger' created.")

        conn.commit()
        cursor.close()
        conn.close()
        print("\n🚀 Database Setup Complete! You can now run the API.")

    except mysql.connector.Error as err:
        print(f"❌ Error: {err}")

if __name__ == "__main__":
    setup_database()
