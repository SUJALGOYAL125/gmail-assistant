from email.utils import parseaddr

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from classify import classify
from database import Job, create_tables, engine, is_processed, save_email
from extract import COLUMNS, EXCEL_FILE, FIELDS, extract, make_safe
from fetch_emails import fetch_emails


def build_job(email):
    details = extract(email)
    if details is None:
        return None

    job = {
        "message_id": email["id"],
        "recruiter_email": make_safe(parseaddr(email["sender"])[1]),
    }
    for field in FIELDS:
        job[field] = make_safe(details.get(field))
    return job


def export_excel():
    with Session(engine) as session:
        jobs = session.scalars(select(Job)).all()
        rows = [{name: getattr(job, name) for name in COLUMNS} for job in jobs]

    pd.DataFrame(rows, columns=COLUMNS).to_excel(EXCEL_FILE, index=False)


def main():
    create_tables()
    processed = 0
    skipped = 0

    for email in fetch_emails():
        if is_processed(email["id"]):
            skipped += 1
            continue

        category = classify(email)
        if category == "Invalid":
            continue

        job = None
        if category == "Job Opportunity":
            job = build_job(email)
            if job is None:
                continue

        save_email(email, category, job)
        processed += 1
        print(f"[{category}] {email['subject']}")

    export_excel()
    print(f"Processed {processed}, skipped {skipped}.")


if __name__ == "__main__":
    main()