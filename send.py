import base64
import os
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Draft, engine
from gmail_auth import get_gmail_service

RESUME = "resume.pdf"


def build_message(service, draft):
    original = service.users().messages().get(
        userId="me", id=draft.message_id, format="metadata"
    ).execute()
    headers = {h["name"].lower(): h["value"] for h in original["payload"]["headers"]}

    message = EmailMessage()
    message["To"] = draft.recipient
    message["Subject"] = draft.subject
    if "message-id" in headers:
        message["In-Reply-To"] = headers["message-id"]
        message["References"] = headers["message-id"]
    message.set_content(draft.body)

    with open(RESUME, "rb") as file:
        message.add_attachment(
            file.read(),
            maintype="application",
            subtype="pdf",
            filename="Sujal_Goyal_Resume.pdf",
        )

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": raw, "threadId": original["threadId"]}


def send_draft(service, session, draft):
    message = build_message(service, draft)

    draft.status = "sending"
    session.commit()

    service.users().messages().send(userId="me", body=message).execute()

    draft.status = "sent"
    session.commit()


def main():
    if not os.path.exists(RESUME):
        print("resume.pdf not found.")
        return

    service = get_gmail_service()

    with Session(engine) as session:
        drafts = session.scalars(
            select(Draft).where(Draft.status == "approved")
        ).all()

        if not drafts:
            print("No approved drafts.")

        for draft in drafts:
            print(f"\nTo: {draft.recipient}\nSubject: {draft.subject}\n\n{draft.body}\n")

            if input("Send this email? (y/n): ").strip().lower() != "y":
                draft.status = "pending"
                session.commit()
                print("Not sent. Run review.py to edit it.")
                continue

            send_draft(service, session, draft)
            print("Sent.")


if __name__ == "__main__":
    main()