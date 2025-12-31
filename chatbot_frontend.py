import streamlit as st
import google.generativeai as genai
import requests
import pandas as pd
import time
import os
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv() # Load environment variables from .env file (for local dev)
API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="S.A.G.E.", page_icon="🛡️", layout="wide")

# --- GEMINI SETUP ---
# Try getting key from Streamlit secrets first (cloud), then environment variable (local)
try:
    api_key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        st.error("⚠️ Gemini API Key missing! Set GEMINI_API_KEY in .env or .streamlit/secrets.toml")
        st.stop()
    genai.configure(api_key=api_key)
except Exception as e:
    st.error(f"Configuration Error: {e}")

# --- SESSION STATE INITIALIZATION ---
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user = None 
    st.session_state.messages = []
if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "login"

# --- 1. AUTHENTICATION PAGE ---
def auth_page():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        with st.container(border=True):
            # Login Header
            st.markdown("<h2 style='text-align: center; color: #2e7d32;'>🛡️ S.A.G.E.</h2>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: grey; font-size: 0.9em;'>Secure AI Guard Engine</p>", unsafe_allow_html=True)
            
            if st.session_state.auth_mode == "login":
                st.markdown("<h3 style='text-align: center;'>Welcome Back!</h3>", unsafe_allow_html=True)
                email = st.text_input("Email Address", key="login_email")
                password = st.text_input("Password", type="password", key="login_pass")
                
                if st.button("LOGIN", type="primary", use_container_width=True):
                    try:
                        resp = requests.post(f"{API_URL}/login", json={"email": email, "password": password})
                        if resp.status_code == 200:
                            st.session_state.authenticated = True
                            st.session_state.user = resp.json()
                            st.rerun()
                        else:
                            st.error("Invalid Credentials")
                    except requests.exceptions.ConnectionError:
                        st.error("⚠️ Backend Offline. Is the FastAPI server running?")
                    except Exception as e:
                        st.error(f"Error: {e}")

                st.markdown("---")
                if st.button("New user? Register Now", type="tertiary"):
                    st.session_state.auth_mode = "signup"
                    st.rerun()

            else:
                st.markdown("<h3 style='text-align: center;'>Create Account</h3>", unsafe_allow_html=True)
                new_email = st.text_input("New Email", key="signup_email")
                new_pass = st.text_input("New Password", type="password", key="signup_pass")
                role = st.selectbox("Select Role", ["guest", "admin"])

                if st.button("REGISTER", type="primary", use_container_width=True):
                    try:
                        resp = requests.post(f"{API_URL}/signup", json={"email": new_email, "password": new_pass, "role": role})
                        if resp.status_code == 200:
                            st.success("Account created! Login now.")
                            time.sleep(1)
                            st.session_state.auth_mode = "login"
                            st.rerun()
                        else:
                            st.error(f"Error: {resp.json().get('detail')}")
                    except:
                        st.error("Connection Error")
                
                st.markdown("---")
                if st.button("Back to Login", type="tertiary"):
                    st.session_state.auth_mode = "login"
                    st.rerun()

# --- 2. MAIN APPLICATION ---
def main_app():
    user = st.session_state.user
    
    # --- SIDEBAR ---
    st.sidebar.subheader("🕒 Recent Chats")
    
    try:
        hist_resp = requests.get(f"{API_URL}/history/{user['user_id']}")
        if hist_resp.status_code == 200:
            history_data = hist_resp.json()
            if history_data:
                # Take the last 5 items
                recent_chats = history_data[:5] 
                for chat in recent_chats:
                    label = (chat['user_prompt'][:20] + '..') if len(chat['user_prompt']) > 20 else chat['user_prompt']
                    st.sidebar.button(f"💬 {label}", key=f"hist_{chat['timestamp']}", help=chat['user_prompt'])
            else:
                st.sidebar.caption("No recent chats.")
    except:
        st.sidebar.caption("Backend Offline")

    st.sidebar.markdown("---")
    st.sidebar.title(f"👤 {user['role'].upper()}")
    st.sidebar.caption(f"ID: **{user['email']}**")
    
    options = ["Chat", "My History"]
    if user['role'] == 'admin':
        options = ["Chat", "All User History", "Blockchain Ledger"]
    choice = st.sidebar.radio("Menu", options)
    
    st.sidebar.markdown("<br>" * 2, unsafe_allow_html=True)
    if st.sidebar.button("Logout", type="primary", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.messages = []
        st.rerun()

    # --- PAGE CONTENT ---
    if choice == "Chat":
        st.header("💬 S.A.G.E. Chat Interface (Powered by Gemini)")
        
        # Display Message History
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Chat Input
        if prompt := st.chat_input("Type your message..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            try:
                # 1. SECURITY CHECK (Call FastAPI Backend)
                scan_payload = {"user_id": user['user_id'], "prompt": prompt}
                response = requests.post(f"{API_URL}/scan", json=scan_payload)
                
                if response.status_code == 200:
                    # 2. GENERATE RESPONSE (SAFE) - Using Google Gemini
                    try:
                        # FIXED: Used 'gemini-pro' instead of 'gemini-1.5-flash'
                        model = genai.GenerativeModel('gemini-2.5-flash')
                        
                        with st.chat_message("assistant"):
                            # Create a placeholder for streaming
                            response_placeholder = st.empty()
                            full_response = ""
                            
                            # Stream response from Gemini
                            stream = model.generate_content(prompt, stream=True)
                            
                            for chunk in stream:
                                if chunk.text:
                                    full_response += chunk.text
                                    response_placeholder.markdown(full_response + "▌")
                            
                            response_placeholder.markdown(full_response)
                        
                        st.session_state.messages.append({"role": "assistant", "content": full_response})

                    except Exception as e:
                        st.error(f"Google Gemini API Error: {e}")
                
                elif response.status_code == 403:
                    # BLOCKED
                    try:
                        reason = response.json().get('detail', {}).get('reason', "Policy Violation")
                    except:
                        reason = "Request Denied by S.A.G.E. Policy."
                        
                    error_msg = f"🚫 **Request Denied**\n\n**S.A.G.E. Reason:** *{reason}*"
                    with st.chat_message("assistant"):
                        st.markdown(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                
                else:
                    # SYSTEM ERROR
                    try:
                         # Try to get the detailed error from backend
                         detail = response.json().get('detail', "Unknown Error")
                         error_msg = f"⚠️ **System Error ({response.status_code})**\n\n{detail}"
                    except:
                         error_msg = f"⚠️ **System Error ({response.status_code})**\n\nUnable to process request."
                         
                    with st.chat_message("assistant"):
                        st.markdown(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})

            except requests.exceptions.ConnectionError:
                st.error("⚠️ Backend API is offline. Run `uvicorn v_guard_api:app --reload`")
            except Exception as e:
                st.error(f"⚠️ Application Error: {e}")

    elif choice in ["My History", "All User History"]:
        st.header("📜 Audit Logs")
        if st.button("Refresh Logs"): st.rerun()
        try:
            resp = requests.get(f"{API_URL}/history/{user['user_id']}")
            if resp.status_code == 200:
                data = resp.json()
                if data:
                    df = pd.DataFrame(data)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.info("No history found.")
        except: st.error("API Error")

    elif choice == "Blockchain Ledger":
        st.header("🔗 Blockchain Ledger")
        st.markdown("Immutable record of all security events (SHA-256 Hashed).")
        if st.button("Refresh Ledger"): st.rerun()
        try:
            resp = requests.get(f"{API_URL}/ledger")
            if resp.status_code == 200:
                data = resp.json()
                if data:
                    df = pd.DataFrame(data)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.info("Blockchain is empty.")
        except: st.error("API Error")

if __name__ == "__main__":
    if st.session_state.authenticated:
        main_app()
    else:
        auth_page()
