"""
config.py
Central configuration for InboxFlow AI.
Holds constants, default settings, and paths used across the app.
"""

import os

# ---- Paths ----
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")   # downloaded from Google Cloud Console
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")               # generated after first OAuth login
DB_FILE = os.path.join(BASE_DIR, "inboxflow.db")

# ---- Gmail API ----
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

# Labels InboxFlow will create/use in Gmail
CATEGORY_LABELS = {
    "Important": "InboxFlow/Important",
    "Support/Complaint": "InboxFlow/Support-Complaint",
    "Promotions/Spam": "InboxFlow/Promotions-Spam",
    "General Queries": "InboxFlow/General-Queries",
}

PRIORITY_LABELS = {
    "High": "InboxFlow/Priority-High",
    "Medium": "InboxFlow/Priority-Medium",
    "Low": "InboxFlow/Priority-Low",
}

CATEGORIES = list(CATEGORY_LABELS.keys())
PRIORITIES = ["High", "Medium", "Low"]

# ---- Groq API ----
# Model choice: fast + strong instruction following, good for JSON-mode style classification
GROQ_MODEL = "llama-3.3-70b-versatile"

# ---- Defaults ----
DEFAULT_FETCH_COUNT = 10
