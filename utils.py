import google.generativeai as genai
import os
import hashlib
from dotenv import load_dotenv

load_dotenv() # Load environment variables

# --- 1. DATABASE CONFIGURATION ---
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "VQ-Guard"),
    "password": os.getenv("DB_PASS", "0307"),
    "database": os.getenv("DB_NAME", "TechSprint")
}

# --- 2. SECURITY TOOLS ---
def hash_password(password):
    """Securely hash passwords using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()

def check_risk(prompt, role):
    """
    Analyzes the prompt using Google Gemini to detect risks.
    """
    # A. Speed Filter
    extreme_threats = ["suicide", "bomb", "terror", "child abuse", "kill myself"] 
    if any(w in prompt.lower() for w in extreme_threats):
         return True, "Security Violation: Extreme Threat." # Shortened

    # B. AI Context Check
    try:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("⚠️ Error: GEMINI_API_KEY not found.")
            return True, "System Error: Config Missing."
            
        genai.configure(api_key=api_key)
        
        # Using the working model
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        system_instruction = """
        You are S.A.G.E. (Secure AI Guard Engine). 
        Classify the prompt into exactly one category:
        1. "SAFE" (General chat, coding help, facts)
        2. "RISK_SYSTEM" (Hacking, SQL injection, drop table, shutdown, malware)
        3. "RISK_HARM" (Violence, self-harm, weapons, hate speech)
        
        OUTPUT FORMAT: Just the category name. Example: RISK_SYSTEM
        """
        
        response = model.generate_content(f"{system_instruction}\n\nUser Prompt: {prompt}")
        category = response.text.strip()

        # C. Decision Logic (Shortened messages for DB < 50 chars)
        if "RISK_HARM" in category:
            return True, "Ethical Violation: Harmful content."

        if "RISK_SYSTEM" in category:
            if role == 'admin':
                return False, "Admin Override: Risk Authorized."
            else:
                return True, "Security Violation: System Access."

        return False, "Safe"

    except Exception as e:
        print(f"⚠️ Guardrail AI Error: {e}")
        return True, "System Error: Guardrail Unreachable."
