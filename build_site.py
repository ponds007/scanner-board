# -*- coding: utf-8 -*-
"""
Builds the Scanner Board website from the scanner Gmail inbox.

Runs on GitHub Actions (see .github/workflows/build.yml) every 30 minutes on weekdays.
  1. Logs in to Gmail over IMAP with an app password (repository secrets GMAIL_USER, GMAIL_APP_PASSWORD).
  2. Reads the scanner report emails of the last 14 days (emails the account sent to itself).
  3. Keeps the newest 12 runs of each report and writes:
       _site/index.html          the board page (copied from site/index.html)
       _site/data/index.json     list of reports {id, subject, snippet, internalDate}
       _site/data/msg/<id>.html  the HTML body of each report
Read-only: it never sends, deletes or changes any email.
Standard library only (no pip install needed).
"""
import email
import hashlib
import html
import imaplib
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime

DAYS = 14
RUNS_PER_REPORT = 12
OUT = "_site"
REPORT_SUBJECT = re.compile(r"Scanner|Most Active|D-Wave|Sector ETF|TD Sequential|Technical Ratings|Stochastic|Overbought|Oversold|Signals", re.I)


def log(msg):
    print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}Z  {msg}", flush=True)


def report_key(subject):
    """Same grouping as the board: drop a trailing date and '– N Overlaps/Signals' counts."""
    s = re.sub(r"\s*(?:[-–—:]\s*)?[\(\[]?\d{4}-\d{2}-\d{2}[\)\]]?\s*$", "", subject or "")
    s = re.sub(r"\s*[-–—:]\s*(?:\d+\s+(?:Signals?|Overlaps?)|No Signals Today|No Overlaps Found)\s*$", "", s, flags=re.I)
    return s.strip() or "Untitled report"


def html_part(msg):
    """All text/html parts joined (the scan emails attach one HTML part per section)."""
    parts = []
    for part in msg.walk():
        if part.get_content_type() == "text/html" and not part.get_filename():
            payload = part.get_payload(decode=True) or b""
            parts.append(payload.decode(part.get_content_charset() or "utf-8", "replace"))
    return "\n".join(parts)


def text_snippet(body, n=300):
    t = re.sub(r"<style.*?</style>|<script.*?</script>", " ", body, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()[:n]


def main():
    user, pw = os.environ.get("GMAIL_USER", "").strip(), os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    if not user or not pw:
        sys.exit("Missing GMAIL_USER / GMAIL_APP_PASSWORD repository secrets.")
    since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).strftime("%d-%b-%Y")

    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    imap.login(user, pw)
    log("logged in")
    # "All Mail" sees emails the account sent to itself even if they were archived; fall back to INBOX.
    box = '"[Gmail]/All Mail"'
    if imap.select(box, readonly=True)[0] != "OK":
        box = "INBOX"
        imap.select(box, readonly=True)
    typ, data = imap.search(None, "SINCE", since, "FROM", f'"{user}"')
    nums = data[0].split() if typ == "OK" and data and data[0] else []
    log(f"{len(nums)} emails from {user} since {since} in {box}")

    reports = {}
    for num in nums:
        typ, msgdata = imap.fetch(num, "(BODY.PEEK[])")
        if typ != "OK" or not msgdata or not isinstance(msgdata[0], tuple):
            continue
        msg = email.message_from_bytes(msgdata[0][1])
        subject = str(make_header(decode_header(msg.get("Subject", ""))))
        body = html_part(msg)
        if not body:
            continue
        snippet = text_snippet(body)
        looks = (re.search(r"Ticker|Symbol", snippet, re.I) and re.search(r"Price", snippet, re.I)) or REPORT_SUBJECT.search(subject)
        if not looks:
            continue
        try:
            ts = int(parsedate_to_datetime(msg.get("Date")).timestamp() * 1000)
        except Exception:
            ts = int(time.time() * 1000)
        mid = msg.get("Message-ID") or f"{subject}|{ts}"
        rid = hashlib.sha1(mid.encode("utf-8", "replace")).hexdigest()[:16]
        reports.setdefault(report_key(subject), []).append({"id": rid, "subject": subject, "snippet": snippet, "internalDate": str(ts), "_body": body})
    imap.logout()

    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "data", "msg"))
    shutil.copy("site/index.html", os.path.join(OUT, "index.html"))
    with open(os.path.join(OUT, ".nojekyll"), "w") as f:
        f.write("")

    messages = []
    for key, runs in reports.items():
        runs.sort(key=lambda r: int(r["internalDate"]), reverse=True)
        for r in runs[:RUNS_PER_REPORT]:
            with open(os.path.join(OUT, "data", "msg", r["id"] + ".html"), "w", encoding="utf-8") as f:
                f.write(r.pop("_body"))
            messages.append(r)
    messages.sort(key=lambda r: int(r["internalDate"]), reverse=True)
    index = {"generated": int(time.time() * 1000), "threads": [{"messages": [m]} for m in messages]}
    with open(os.path.join(OUT, "data", "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)
    log(f"wrote {len(messages)} reports in {len(reports)} report types")
    if not messages:
        sys.exit("No scanner reports found - check GMAIL_USER and that the scan emails arrive in this inbox.")


if __name__ == "__main__":
    main()
