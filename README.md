# 🛡️ S.A.G.E. (Secure AI Guard Engine)

S.A.G.E. is a security layer designed to intercept, analyze, and authorize User prompts before they reach Large Language Models (LLMs). It utilizes **Google Gemini** for context-aware risk analysis and a **Blockchain Ledger** to ensure immutable logging of security events.

![SAGE Logo](sage_logo.png)

## 🚀 Features
* **Real-time Risk Analysis:** Uses Gemini 2.5 Flash to detect System Risks (SQLi) and Harmful Content.
* **Blockchain Logging:** All blocked prompts and Admin overrides are hashed (SHA-256) and stored in a tamper-proof ledger.
* **Role-Based Access Control (RBAC):** Distinction between Guests (strict) and Admins (override capabilities).
* **Audit Trail:** Full SQL-based chat history and audit logs.

## 🛠️ Tech Stack
* **Backend:** FastAPI, Python 3.9+
* **Frontend:** Streamlit
* **Database:** MySQL
* **AI Engine:** Google Gemini API
* **Security:** SHA-256 Hashing

## 📦 Installation

1. Clone the repo:
   ```bash
   git clone [https://github.com/AnbuselvanArumugam/S.A.G.E.-AI-Guard-Engine.git](https://github.com/AnbuselvanArumugam/S.A.G.E.-AI-Guard-Engine.git)
