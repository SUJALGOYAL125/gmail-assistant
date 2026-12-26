import os
import subprocess

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Draft, engine

EDIT_FILE = "draft.txt"


def edit_body(body):
    with open(EDIT_FILE, "w", encoding="utf-8") as file:
        file.write(body)

    subprocess.Popen(["notepad", EDIT_FILE])
    input("Edit in Notepad, press Ctrl+S, then come back here and press Enter...")

    with open(EDIT_FILE, encoding="utf-8") as file:
        new_body = file.read().strip()

    os.remove(EDIT_FILE)
    return new_body


def review(draft):
    while True:
        print(f"\nTo: {draft.recipient}\nSubject: {draft.subject}\n\n{draft.body}\n")
        choice = input("[a]pprove  [e]dit  [r]eject  [s]kip: ").strip().lower()

        if choice == "e":
            draft.body = edit_body(draft.body)
        elif choice == "a" and draft.body:
            draft.status = "approved"
            return
        elif choice == "r":
            draft.status = "rejected"
            return
        elif choice == "s":
            return


def main():
    with Session(engine) as session:
        drafts = session.scalars(
            select(Draft).where(Draft.status == "pending")
        ).all()

        if not drafts:
            print("No pending drafts.")

        for draft in drafts:
            review(draft)
            session.commit()
            print("Status:", draft.status)


if __name__ == "__main__":
    main()