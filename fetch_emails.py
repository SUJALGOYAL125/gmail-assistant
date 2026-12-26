import base64
import html
import re

from gmail_auth import get_gmail_service


def decode(data):
    raw = base64.urlsafe_b64decode(data + "==")
    return raw.decode("utf-8", errors="replace")


def find_text(part, mime_type):
    if part.get("mimeType") == mime_type and not part.get("filename"):
        data = part.get("body", {}).get("data")
        if data:
            return decode(data)

    for child in part.get("parts", []):
        text = find_text(child, mime_type)
        if text:
            return text

    return ""


def clean(text):
    text = re.sub(r"[\u00ad\u034f\u200b-\u200f\u2060\ufeff]", "", text)
    return " ".join(text.split())


def get_body(payload):
    text = find_text(payload, "text/plain")

    if not text:
        page = find_text(payload, "text/html")
        page = re.sub(r"(?s)<!--.*?-->", " ", page)
        page = re.sub(r"(?is)<(head|style|script|xml)\b.*?</\1>", " ", page)
        page = re.sub(r"<[^>]+>", " ", page)
        text = html.unescape(page)

    return clean(text)


def fetch_emails(limit=50):
    service = get_gmail_service()
    result = service.users().messages().list(
        userId="me", labelIds=["INBOX"], maxResults=limit
    ).execute()

    emails = []
    for item in result.get("messages", []):
        message = service.users().messages().get(
            userId="me", id=item["id"], format="full"
        ).execute()

        headers = {
            h["name"].lower(): h["value"] for h in message["payload"]["headers"]
        }

        emails.append({
            "id": item["id"],
            "sender": headers.get("from", ""),
            "subject": headers.get("subject", ""),
            "date": headers.get("date", ""),
            "body": get_body(message["payload"]),
        })

    return emails


if __name__ == "__main__":
    for number, email in enumerate(fetch_emails(), start=1):
        print(f"\n--- Email {number} ---")
        print("From:   ", email["sender"])
        print("Subject:", email["subject"])
        print("Date:   ", email["date"])
        print("Body:   ", email["body"][:200])