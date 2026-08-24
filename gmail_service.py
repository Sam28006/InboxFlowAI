"""
gmail_service.py
Handles all Gmail API interaction:
- OAuth 2.0 authentication
- Fetching emails
- Parsing email content (subject, sender, body)
- Applying labels
- Sending replies
- Marking read/unread

Requires a `credentials.json` (OAuth client, "Desktop app" type) downloaded
from Google Cloud Console and placed next to this file.
"""

import base64
import os
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import CREDENTIALS_FILE, TOKEN_FILE, GMAIL_SCOPES


def authenticate():
    """
    Returns an authenticated Gmail API service object.
    Runs the OAuth flow (opens a local browser window) the first time,
    then reuses/refreshes the cached token on subsequent runs.
    """
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, GMAIL_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    "credentials.json not found. Download an OAuth 'Desktop app' "
                    "client from Google Cloud Console and place it in the project folder."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, GMAIL_SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def is_authenticated() -> bool:
    return os.path.exists(TOKEN_FILE)


def fetch_unread_emails(service, max_results: int = 10):
    """Returns a list of message stubs ({'id', 'threadId'}) for unread inbox mail."""
    results = (
        service.users()
        .messages()
        .list(userId="me", labelIds=["INBOX", "UNREAD"], maxResults=max_results)
        .execute()
    )
    return results.get("messages", [])


def _get_header(headers, name):
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _extract_body(payload) -> str:
    """Recursively walk the MIME payload to find a plain-text body."""
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode(
            "utf-8", errors="ignore"
        )

    if "parts" in payload:
        # Prefer text/plain, fall back to text/html stripped of tags
        for part in payload["parts"]:
            if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode(
                    "utf-8", errors="ignore"
                )
        for part in payload["parts"]:
            text = _extract_body(part)
            if text:
                return text

    if payload.get("mimeType") == "text/html" and payload.get("body", {}).get("data"):
        html = base64.urlsafe_b64decode(payload["body"]["data"]).decode(
            "utf-8", errors="ignore"
        )
        import re

        return re.sub("<[^<]+?>", " ", html)

    return ""


def get_email_content(service, msg_id: str) -> dict:
    """Fetches and parses a single email into a clean dict."""
    msg = service.users().messages().get(userId="me", id=msg_id, format="full").execute()

    headers = msg["payload"].get("headers", [])
    subject = _get_header(headers, "Subject") or "(no subject)"
    sender = _get_header(headers, "From") or "(unknown sender)"
    body = _extract_body(msg["payload"]).strip()
    snippet = msg.get("snippet", "")

    return {
        "gmail_id": msg["id"],
        "thread_id": msg["threadId"],
        "subject": subject,
        "sender": sender,
        "body": body[:6000],  # cap body length sent to the LLM
        "snippet": snippet,
    }


def get_or_create_label(service, label_name: str) -> str:
    """Returns the labelId for label_name, creating it (with nested path) if missing."""
    labels = service.users().labels().list(userId="me").execute().get("labels", [])
    for label in labels:
        if label["name"] == label_name:
            return label["id"]

    created = (
        service.users()
        .labels()
        .create(
            userId="me",
            body={
                "name": label_name,
                "labelListVisibility": "labelShow",
                "messageListVisibility": "show",
            },
        )
        .execute()
    )
    return created["id"]


def apply_labels(service, msg_id: str, label_ids: list):
    service.users().messages().modify(
        userId="me", id=msg_id, body={"addLabelIds": label_ids}
    ).execute()


def mark_as_read(service, msg_id: str):
    service.users().messages().modify(
        userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()


def send_reply(service, to: str, subject: str, body: str, thread_id: str, msg_id: str):
    """Sends a reply within the original thread."""
    original = (
        service.users()
        .messages()
        .get(userId="me", id=msg_id, format="metadata", metadataHeaders=["Message-ID"])
        .execute()
    )
    headers = original["payload"].get("headers", [])
    message_id_header = _get_header(headers, "Message-ID")

    reply_subject = subject if subject.lower().startswith("re:") else f"Re: {subject}"

    mime_msg = MIMEText(body)
    mime_msg["to"] = to
    mime_msg["subject"] = reply_subject
    if message_id_header:
        mime_msg["In-Reply-To"] = message_id_header
        mime_msg["References"] = message_id_header

    raw = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode()

    try:
        return (
            service.users()
            .messages()
            .send(userId="me", body={"raw": raw, "threadId": thread_id})
            .execute()
        )
    except HttpError as e:
        raise RuntimeError(f"Failed to send reply: {e}")