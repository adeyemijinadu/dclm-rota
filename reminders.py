"""Email each worker 7 days and 2 days before their duty.

Reads rota.json from the repository. Worker email addresses are kept in the
WORKER_EMAILS secret (a JSON object: {"Bro Jason": "jason@example.com", ...})
so they are never published on the website.
"""
import datetime, json, os, smtplib, ssl, sys
from email.message import EmailMessage
from zoneinfo import ZoneInfo

LEADS = (7, 2)
today = datetime.datetime.now(ZoneInfo("Europe/Brussels")).date()
rota = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rota.json"), encoding="utf-8"))
emails = json.loads(os.environ.get("WORKER_EMAILS") or "{}")
site = (os.environ.get("SITE_URL") or "").rstrip("/")
dry = (os.environ.get("DRY_RUN") or "false").lower() == "true"
user, pw = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASS")
coord = os.environ.get("COORDINATOR_EMAIL") or user

def label(s):
    return "Sunday Worship Service" if s["kind"] == "sunday" else "Friday Prayer Meeting"

def nice(d):
    return d.strftime("%A %-d %B %Y")

outbox, no_email = [], []
for s in rota["services"]:
    if s.get("status") != "rota":
        continue
    d = datetime.date.fromisoformat(s["date"])
    lead = (d - today).days
    if lead not in LEADS:
        continue
    duties = {}
    for sl in s["slots"]:
        for p in sl["people"]:
            duties.setdefault(p, []).append(sl)
    info = s.get("info") or {}
    for person, slots in duties.items():
        addr = emails.get(person)
        if not addr:
            no_email.append(f"{person} ({s['date']})")
            continue
        lines = [f"Dear {person},", "",
                 f"This is a reminder that you are ministering at the {label(s)} "
                 f"{'next week' if lead == 7 else 'in 2 days'}, on {nice(d)} ({s['place']}).", ""]
        for sl in slots:
            lines.append(f"  • {sl['role']}: {sl['start']}–{sl['end']}")
        keys = {sl["key"] for sl in slots}
        extra = []
        if s["kind"] == "sunday":
            if keys & {"asts", "ysts", "qa"} and info.get("sts"):
                extra.append(f"STS lesson: {info['sts']} ({info.get('stsText','')})")
            if "ghs" in keys and info.get("hymn"):
                extra.append(f"Hymn: {info['hymn']}")
        elif info.get("topic"):
            extra.append(f"Theme: {info['topic']} ({info.get('text','')})")
        if extra:
            lines += [""] + extra
        for n in s.get("notes", []):
            lines.append(f"Note: {n}")
        if site:
            lines += ["", f"Full programme: {site}/?date={s['date']}"]
        lines += ["", "If you cannot serve, please tell Pastor Yemi as soon as possible so a replacement can be arranged.",
                  "", "God bless you,", "DCLM Belgium"]
        subj = f"Reminder: {slots[0]['role']} – {label(s)}, {d.strftime('%a %-d %b')}"
        outbox.append((addr, person, subj, "\n".join(lines)))

print(f"{today}: {len(outbox)} reminder(s) to send; no email for: {', '.join(no_email) or 'none'}")
for addr, person, subj, _ in outbox:
    print(f"  -> {person}: {subj}")
if dry or not outbox and not no_email:
    sys.exit(0)
if not (user and pw):
    sys.exit("SMTP_USER / SMTP_PASS secrets are missing")

with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as smtp:
    smtp.login(user, pw)
    for addr, person, subj, body in outbox:
        m = EmailMessage(); m["From"] = f"DCLM Belgium Rota <{user}>"; m["To"] = addr; m["Subject"] = subj
        m.set_content(body); smtp.send_message(m)
    if no_email and coord:
        m = EmailMessage(); m["From"] = f"DCLM Belgium Rota <{user}>"; m["To"] = coord
        m["Subject"] = f"Rota reminders: {len(no_email)} worker(s) without an email address"
        m.set_content("These workers have duties coming up but no email address in WORKER_EMAILS, "
                      "so they were not reminded:\n\n" + "\n".join("  • " + x for x in no_email))
        smtp.send_message(m)
print("Sent.")
