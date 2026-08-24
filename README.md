# InboxFlowAI
# InboxFlow AI for Gmail

An AI-powered Gmail triage system built with **Python + Streamlit**, using the **Gmail API**
for email access and the **Groq API** for classification, priority detection, and
automated reply drafting.

## Features

- 🔐 Secure OAuth2 Gmail connection (read, label, send)
- 🧠 AI classification into Important / Support-Complaint / Promotions-Spam / General Queries
- ⚡ Priority detection (High / Medium / Low)
- 🤖 Context-aware draft replies (approve-before-send or auto-send)
- 🏷️ Automatic Gmail label creation & application
- 📊 Dashboard with category/priority analytics
- 🗂️ Persistent SQLite log with CSV export

## 1. Project Structure

```
inboxflow/
├── app.py              # Streamlit UI / main entry point
├── gmail_service.py     # Gmail API auth, fetch, label, send
├── ai_engine.py          # Groq-powered classification & reply generation
├── database.py           # SQLite logging
├── config.py              # Settings & constants
├── requirements.txt
└── README.md
```

## 2. Prerequisites

### a) Google Cloud / Gmail API setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/) → create/select a project.
2. Enable the **Gmail API** (APIs & Services → Library → search "Gmail API" → Enable).
3. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
   - Application type: **Desktop app**
   - Download the resulting JSON file, rename it to `credentials.json`,
     and place it in the project root (same folder as `app.py`).
4. Configure the OAuth consent screen (External is fine for personal use;
   add your own Gmail address as a test user while the app is unpublished).

### b) Groq API key
1. Create a free account at [console.groq.com](https://console.groq.com/).
2. Generate an API key.
3. You'll paste this into the Streamlit sidebar at runtime — it is **not** stored in code.

## 3. Installation

```bash
pip install -r requirements.txt
```

## 4. Run

```bash
streamlit run app.py
```

On first run, click **"Connect Gmail account"** in the sidebar — a browser window will
open for Google sign-in/consent. A `token.json` is then cached locally so you won't need
to re-authenticate every time (until it expires or is revoked).

## 5. Usage

1. Paste your **Groq API key** in the sidebar.
2. Click **Connect Gmail account** (first time only).
3. Adjust settings: number of emails to fetch, auto-send toggle, label/mark-read toggles.
4. Go to **📥 Process Inbox** → click **Fetch & Analyze**.
5. Review each email's AI classification and draft reply; edit the reply if needed,
   then **Approve & Send**, apply labels only, or skip.
6. Check **📊 Dashboard** for category/priority analytics and **🗂️ Logs** for full history
   (exportable as CSV).

## 6. Notes on Security & Privacy

- OAuth tokens (`token.json`) and Gmail credentials (`credentials.json`) are stored
  **locally only** — never commit them to version control.
- The Groq API key is entered per-session in the UI (masked input) and never persisted to disk.
- Email bodies sent to Groq for classification/reply-drafting are truncated (≈4000 chars)
  and not stored by this app beyond the local SQLite log (which stores only classification
  metadata + the drafted reply, not the full original body).
- Add `credentials.json`, `token.json`, and `inboxflow.db` to your `.gitignore`.

## 7. Customization

- **Add/rename categories**: edit `CATEGORY_LABELS` in `config.py` and the category list
  in `ai_engine.py`'s system prompt.
- **Change the Groq model**: edit `GROQ_MODEL` in `config.py` (e.g. swap to a smaller/faster
  or larger model available on Groq).
- **Zapier / Make integration**: add a webhook POST call inside the "Apply Labels Only" /
  automation block in `app.py` to forward classified emails to an external workflow.
  