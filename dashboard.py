import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API = "http://127.0.0.1:8000"
HEADERS = {"X-Assistant-Key": os.environ["ASSISTANT_KEY"]}


def call(method, path, **kwargs):
    try:
        response = requests.request(
            method, API + path, headers=HEADERS, timeout=900, **kwargs
        )
    except requests.ConnectionError:
        st.error("The API is not running. Start it with: uvicorn api:app")
        st.stop()

    if not response.ok:
        st.error(f"{response.status_code}: {response.text}")
        st.stop()
    return response.json()


def show_draft(draft):
    path = f"/drafts/{draft['message_id']}"
    status = draft["status"]
    closed = status not in ("pending", "approved")

    with st.expander(f"[{status}] {draft['subject']}", expanded=not closed):
        st.text(f"To: {draft['recipient']}")
        text = st.text_area(
            "Message", draft["body"], height=200,
            key=f"body-{draft['message_id']}", disabled=closed,
        )
        if closed:
            return

        changed = text != draft["body"]
        if changed:
            st.warning("Save your changes before approving or sending.")

        save, approve, reject = st.columns(3)
        if save.button("Save", key=f"save-{path}", disabled=not changed):
            call("put", path, json={"body": text})
            st.rerun()
        if approve.button("Approve", key=f"approve-{path}",
                          disabled=changed or status != "pending"):
            call("post", path + "/approve")
            st.rerun()
        if reject.button("Reject", key=f"reject-{path}"):
            call("post", path + "/reject")
            st.rerun()

        if status == "approved" and not changed:
            if st.button("Send with resume", key=f"send-{path}", type="primary"):
                call("post", path + "/send")
                st.rerun()


st.set_page_config(page_title="AI Email Assistant", layout="wide")
st.title("AI Email Assistant")

page = st.sidebar.radio("Navigation", ["Inbox", "Job Opportunities", "Email Drafts"])

if st.sidebar.button("Sync Emails"):
    with st.spinner("Processing new emails..."):
        call("post", "/sync")
    st.sidebar.success("Sync finished.")

emails = call("get", "/emails")
jobs = call("get", "/jobs")
drafts = call("get", "/drafts")

first, second, third = st.columns(3)
first.metric("Processed emails", len(emails))
second.metric("Job records", len(jobs))
third.metric("Pending drafts", sum(d["status"] == "pending" for d in drafts))

if page == "Inbox":
    st.dataframe(emails)
elif page == "Job Opportunities":
    st.dataframe(jobs)
else:
    if st.button("Generate Drafts"):
        with st.spinner("Writing drafts..."):
            call("post", "/drafts/generate")
        st.rerun()
    for draft in drafts:
        show_draft(draft)