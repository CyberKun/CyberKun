"""Regenerate public profile graphics. Each service can refresh independently."""
import datetime
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

assets = Path("assets")
today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
blue = "#58baff"


def fetch(url, query=None):
    body = json.dumps({"query": query}).encode() if query else None
    req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "CyberKun-profile"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def svg(name, width, height, content):
    (assets / (name + ".svg")).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
<rect width="100%" height="100%" rx="14" fill="#0b121e"/>
<g font-family="Arial, sans-serif" fill="#edf6ff">{content}</g></svg>
""", encoding="utf-8")


def card(name, title, value, detail, color):
    svg(name, 420, 146, f"""
<circle cx="26" cy="28" r="5" fill="{color}"/>
<text x="41" y="34" font-size="17" font-weight="bold">{title}</text>
<text x="396" y="33" text-anchor="end" fill="#a5b9ce" font-size="14">{today}</text>
<text x="22" y="84" font-weight="bold" font-size="36" fill="{color}">{value}</text>
<text x="23" y="121" font-size="17">{detail}</text>""")


def codeforces():
    u = fetch("https://codeforces.com/api/user.info?handles=Bruten")["result"][0]
    assert u["handle"] == "Bruten"
    card("codeforces", "Codeforces / Bruten", f'{int(u["rating"])} rating',
         f'Peak rating {int(u["maxRating"])}', blue)


def leetcode():
    data = fetch("https://leetcode.com/graphql/", '{matchedUser(username:"Onee_Chan"){submitStats{acSubmissionNum{difficulty count}}}}')
    counts = {row["difficulty"]: int(row["count"]) for row in data["data"]["matchedUser"]["submitStats"]["acSubmissionNum"]}
    card("leetcode", "LeetCode / Onee_Chan", f'{counts["All"]} solved',
         '   ·   '.join(f'{counts[key]} {key.lower()}' for key in ("Easy","Medium","Hard")), "#71e1d1")


def activity():
    query = 'query {user(login:"CyberKun"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
    data = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + query], timeout=40))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-26:]
    assert len(weeks) == 26
    totals = [sum(day["contributionCount"] for day in w["contributionDays"]) for w in weeks]
    bars = ""
    for i, total in enumerate(totals):
        h = max(3, round(86 * total / max(1, max(totals))))
        x = 25 + i*31
        bars += f'<rect x="{x}" y="{147-h}" width="20" height="{h}" rx="3" fill="{blue if total else "#24354a"}"/>'
        if i in (0, 5, 10, 15, 20, 25):
            day = datetime.date.fromisoformat(weeks[i]["contributionDays"][0]["date"])
            bars += f'<text x="{x+10}" y="172" text-anchor="middle" font-size="14" fill="#b4c7db">{day:%d %b}</text>'
    svg("activity", 845, 190, f"""
<text x="23" y="35" font-size="21" font-weight="bold">{sum(totals):,} GitHub contributions</text>
<text x="821" y="34" text-anchor="end" font-size="16" fill="{blue}">26 weeks · through {today}</text>{bars}""")


success = 0
for refresh in (codeforces, leetcode, activity):
    try:
        refresh()
        success += 1
    except Exception as exc:
        print(f"::warning::{refresh.__name__} refresh failed ({type(exc).__name__})")
sys.exit(0 if success else 1)
