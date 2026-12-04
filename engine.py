"""Core YouTube monetization & growth workflow engine.

Implements the exact scoring and analysis logic from:
- yt-viral (median-multiple outlier ranking & title formula classification)
- yt-script (5-property weakest-link hook scoring & 21-formula matching)
- yt-package (title + thumbnail pairing lint & truncation checks)
- yt-plan (capacity-aware weekly upload plan)
"""

from __future__ import annotations

import json
import os
import re
import statistics
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "hooks.json"), encoding="utf-8") as _f:
    FORMULAS: list[dict[str, Any]] = json.load(_f)["hooks"]


# ---------------------------------------------------------------------------
# Niche presets & realistic sample datasets for immediate testing
# ---------------------------------------------------------------------------

NICHES: list[dict[str, Any]] = [
    {
        "id": "ai-tools",
        "name": "AI Tools & Workflow Automation",
        "tagline": "Fastest speed-to-YPP with strong SaaS/tech RPM and affiliate upside",
        "rpm_tier1": "$5 – $12",
        "rpm_india": "$0.60 – $1.80",
        "speed_score": 95,
        "rpm_score": 80,
        "format": "Faceless / Screen-record or Talking-head",
        "monetization_levers": [
            "SaaS affiliate commissions (20%–40% recurring)",
            "AdSense mid-rolls on 8+ min tutorials",
            "B2B / AI tool sponsorships",
        ],
        "sample_videos": [
            {"channel": "FlowCraft AI", "title": "How I Automated 80% of My Client Work with 3 Free AI Tools", "views": 184000, "duration": 640, "url": "https://youtube.com/watch?v=sample1"},
            {"channel": "FlowCraft AI", "title": "Why 90% of People Fail at Prompting (Fix This in 4 Minutes)", "views": 142000, "duration": 510, "url": "https://youtube.com/watch?v=sample2"},
            {"channel": "FlowCraft AI", "title": "Weekly AI News Roundup #14", "views": 18500, "duration": 720, "url": "https://youtube.com/watch?v=sample3"},
            {"channel": "FlowCraft AI", "title": "Building a Simple Chatbot in Python", "views": 21000, "duration": 890, "url": "https://youtube.com/watch?v=sample4"},
            {"channel": "FlowCraft AI", "title": "My Notion AI Setup Tour", "views": 24000, "duration": 540, "url": "https://youtube.com/watch?v=sample5"},
            {"channel": "AutoStack", "title": "Stop Paying $20/mo for AI: 5 Open-Source Tools That Run Locally", "views": 310000, "duration": 710, "url": "https://youtube.com/watch?v=sample6"},
            {"channel": "AutoStack", "title": "I Tested 12 AI Video Editors So You Don't Have To", "views": 195000, "duration": 820, "url": "https://youtube.com/watch?v=sample7"},
            {"channel": "AutoStack", "title": "n8n Basics Tutorial for Beginners", "views": 34000, "duration": 960, "url": "https://youtube.com/watch?v=sample8"},
            {"channel": "AutoStack", "title": "API Key Setup Guide", "views": 19000, "duration": 360, "url": "https://youtube.com/watch?v=sample9"},
            {"channel": "AutoStack", "title": "Zapier vs Make Pricing Breakdown", "views": 29000, "duration": 580, "url": "https://youtube.com/watch?v=sample10"},
        ],
    },
    {
        "id": "software-howto",
        "name": "Niche Software & App Troubleshooting",
        "tagline": "High-intent search traffic with high watch-time completion",
        "rpm_tier1": "$4 – $10",
        "rpm_india": "$0.40 – $1.20",
        "speed_score": 90,
        "rpm_score": 72,
        "format": "Faceless Screen-record + Clear Voiceover",
        "monetization_levers": [
            "Evergreen search AdSense",
            "Software license & plugin affiliates",
            "Digital templates / cheat sheets",
        ],
        "sample_videos": [
            {"channel": "FixItFast Tech", "title": "Why Windows 11 Runs Slow After Update (And the 60-Second Fix)", "views": 260000, "duration": 495, "url": "https://youtube.com/watch?v=sw1"},
            {"channel": "FixItFast Tech", "title": "Stop Using Chrome Extensions Like This — 4 Settings Killing Your RAM", "views": 175000, "duration": 530, "url": "https://youtube.com/watch?v=sw2"},
            {"channel": "FixItFast Tech", "title": "How to Export Transparent Video in DaVinci Resolve", "views": 32000, "duration": 420, "url": "https://youtube.com/watch?v=sw3"},
            {"channel": "FixItFast Tech", "title": "OBS Mic Filter Settings 2026", "views": 28000, "duration": 510, "url": "https://youtube.com/watch?v=sw4"},
            {"channel": "FixItFast Tech", "title": "Clean Install Guide", "views": 22000, "duration": 680, "url": "https://youtube.com/watch?v=sw5"},
        ],
    },
    {
        "id": "personal-finance",
        "name": "Personal Finance, Investing & Side Hustles",
        "tagline": "Highest AdSense RPM; pair with timely hooks to accelerate early views",
        "rpm_tier1": "$10 – $22+",
        "rpm_india": "$0.80 – $2.20",
        "speed_score": 70,
        "rpm_score": 98,
        "format": "Talking-head or Motion-graphics Explainers",
        "monetization_levers": [
            "Top-tier Finance & Broker AdSense RPM",
            "Credit card, brokerage & banking affiliates",
            "Budgeting spreadsheets & courses",
        ],
        "sample_videos": [
            {"channel": "Clarity Wealth", "title": "The 50/30/20 Rule Is Broken in 2026 — Do This With $3,000/mo Instead", "views": 410000, "duration": 690, "url": "https://youtube.com/watch?v=pf1"},
            {"channel": "Clarity Wealth", "title": "I Tracked Every Dollar for 90 Days: Where Middle-Class Money Leaks", "views": 285000, "duration": 740, "url": "https://youtube.com/watch?v=pf2"},
            {"channel": "Clarity Wealth", "title": "Index Funds Explained Simply", "views": 48000, "duration": 600, "url": "https://youtube.com/watch?v=pf3"},
            {"channel": "Clarity Wealth", "title": "High Yield Savings Account Update", "views": 39000, "duration": 480, "url": "https://youtube.com/watch?v=pf4"},
            {"channel": "Clarity Wealth", "title": "Roth IRA Contribution Limits", "views": 42000, "duration": 520, "url": "https://youtube.com/watch?v=pf5"},
        ],
    },
    {
        "id": "productivity",
        "name": "Productivity Systems & Digital Second Brains",
        "tagline": "Global appeal, strong retention, and high-margin digital product sales",
        "rpm_tier1": "$5 – $11",
        "rpm_india": "$0.50 – $1.40",
        "speed_score": 82,
        "rpm_score": 78,
        "format": "Desk/Screen Walkthroughs or Aesthetic Talking-head",
        "monetization_levers": [
            "Notion / Obsidian paid templates",
            "Productivity app sponsorships",
            "AdSense on 10–15 min deep dives",
        ],
        "sample_videos": [
            {"channel": "Systemized", "title": "I Deleted 14 Productivity Apps and Built This 1-Page System", "views": 230000, "duration": 650, "url": "https://youtube.com/watch?v=pr1"},
            {"channel": "Systemized", "title": "Why Your To-Do List Makes You Procrastinate (3-Minute Reset)", "views": 164000, "duration": 560, "url": "https://youtube.com/watch?v=pr2"},
            {"channel": "Systemized", "title": "Notion Calendar Walkthrough", "views": 31000, "duration": 590, "url": "https://youtube.com/watch?v=pr3"},
            {"channel": "Systemized", "title": "My Morning Routine", "views": 27000, "duration": 430, "url": "https://youtube.com/watch?v=pr4"},
            {"channel": "Systemized", "title": "Obsidian Plugins I Use", "views": 35000, "duration": 610, "url": "https://youtube.com/watch?v=pr5"},
        ],
    },
]


# ---------------------------------------------------------------------------
# yt-viral: swipe.py logic
# ---------------------------------------------------------------------------

def classify_title_formula(title: str) -> str:
    scored = []
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, title, re.I))
        if n:
            scored.append((n, f["name"]))
    scored.sort(reverse=True)
    return scored[0][1] if scored else "Unclassified"


def analyze_viral(videos: list[dict[str, Any]], min_multiple: float = 1.5) -> dict[str, Any]:
    by_channel: dict[str, list[dict[str, Any]]] = {}
    for r in videos:
        ch = (r.get("channel") or "?").strip() or "?"
        by_channel.setdefault(ch, []).append(r)

    outliers: list[dict[str, Any]] = []
    skipped_thin: list[dict[str, Any]] = []

    for ch, vids in by_channel.items():
        if len(vids) < 4:
            skipped_thin.append({"channel": ch, "count": len(vids)})
            continue
        views_list = [float(v.get("views", 0) or 0) for v in vids]
        med = statistics.median(views_list) if views_list else 0
        for v in vids:
            vw = float(v.get("views", 0) or 0)
            mult = (vw / med) if med else 0.0
            if mult >= min_multiple:
                outliers.append({
                    "channel": ch,
                    "title": v.get("title", ""),
                    "views": int(vw),
                    "median": int(med),
                    "multiple": round(mult, 2),
                    "formula": classify_title_formula(v.get("title", "")),
                    "url": v.get("url", ""),
                    "duration": int(v.get("duration", 0) or 0),
                })

    outliers.sort(key=lambda r: -r["multiple"])
    formula_counts: dict[str, int] = {}
    for o in outliers:
        formula_counts[o["formula"]] = formula_counts.get(o["formula"], 0) + 1

    return {
        "total_videos": len(videos),
        "total_channels": len(by_channel),
        "min_multiple": min_multiple,
        "outliers": outliers,
        "skipped_thin_channels": skipped_thin,
        "formula_breakdown": [
            {"formula": k, "count": v}
            for k, v in sorted(formula_counts.items(), key=lambda x: -x[1])
        ],
    }


# ---------------------------------------------------------------------------
# yt-script: hookscore.py logic
# ---------------------------------------------------------------------------

FILLER = {"basically", "actually", "literally", "just", "really", "very", "so", "kind", "sort", "like",
          "guys", "hey", "welcome", "today", "video", "subscribe", "channel"}
HOOK_VAGUE = {"amazing", "incredible", "insane", "crazy", "huge", "massive", "game", "changer", "secret",
              "powerful", "ultimate", "best", "revolutionary", "mind", "blowing", "unbelievable"}
CONCRETE = re.compile(r"\b(\d[\d,.]*\s?(%|k|m|x|s|h)?|\$\d|\d+\s?(second|minute|hour|day|week|month|year)s?)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|before|stop|never|die|dying|dead)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually)\b", re.I)

FIX = {
    "SPECIFICITY": "Swap one adjective for a concrete number, a named tool, or a timeframe.",
    "ADDRESS": "Say 'you' or 'your' in the first six words.",
    "STAKES": "Name what it costs the viewer to keep doing it the old way.",
    "CURIOSITY": "Cut the half of the sentence that answers itself.",
    "BREVITY": "Aim for 9 to 24 words—read it out loud and stop where you run out of breath.",
}


def _hook_words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9'%$.]+", t.lower())


def _specificity(t: str) -> int:
    w = _hook_words(t)
    if not w:
        return 0
    nums = len(CONCRETE.findall(t))
    vague = sum(1 for x in w if x in HOOK_VAGUE)
    filler = sum(1 for x in w if x in FILLER)
    s = 34 + nums * 22 - vague * 16 - filler * 5
    s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    return max(0, min(100, s))


def _address(t: str) -> int:
    n = len(YOU.findall(t))
    first = 30 if YOU.search(" ".join(t.split()[:6])) else 0
    return max(0, min(100, 26 + n * 20 + first))


def _stakes(t: str) -> int:
    n = len(STAKE.findall(t))
    return max(0, min(100, 22 + n * 26 + (14 if CONCRETE.search(t) else 0)))


def _curiosity(t: str) -> int:
    n = len(CURIOSITY.findall(t))
    q = 18 if t.strip().endswith("?") else 0
    closed = -18 if re.search(r"\b(because|so that|which means)\b", t, re.I) else 0
    return max(0, min(100, 24 + n * 17 + q + closed))


def _brevity(t: str) -> int:
    n = len(_hook_words(t))
    if n == 0:
        return 0
    if 9 <= n <= 24:
        return 100
    if n < 9:
        return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)


def score_hook(text: str) -> dict[str, Any]:
    t = text.strip()
    parts = {
        "SPECIFICITY": _specificity(t),
        "ADDRESS": _address(t),
        "STAKES": _stakes(t),
        "CURIOSITY": _curiosity(t),
        "BREVITY": _brevity(t),
    }
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))

    best_name, hits = "Unclassified", 0
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, t, re.I))
        if n > hits:
            best_name, hits = f["name"], n

    band = "STRONG" if verdict >= 72 else "WORKABLE" if verdict >= 55 else "WEAK"
    low = min(parts, key=lambda k: parts[k])
    return {
        "hook": t,
        "word_count": len(_hook_words(t)),
        "properties": parts,
        "verdict": verdict,
        "band": band,
        "formula": best_name,
        "matched": hits,
        "weakest": low,
        "fix": FIX[low],
    }


# ---------------------------------------------------------------------------
# yt-package: title.py logic
# ---------------------------------------------------------------------------

DESKTOP, MOBILE, HARD = 60, 40, 100
TITLE_VAGUE = {
    "amazing", "incredible", "insane", "crazy", "huge", "massive", "ultimate", "best",
    "powerful", "secret", "revolutionary", "mindblowing", "epic", "perfect", "complete", "everything",
}
STOP = {
    "the", "a", "an", "of", "for", "to", "in", "on", "and", "or", "is", "are",
    "with", "your", "you", "my", "i", "this", "that", "it", "how", "what", "why",
}


def _title_words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", t.lower())


def lint_title(title: str, thumb: str | None = None) -> dict[str, Any]:
    t = title.strip()
    n = len(t)
    issues: list[dict[str, str]] = []
    good: list[str] = []

    if n > HARD:
        issues.append({"kind": "length", "message": f"{n} characters — YouTube's hard limit is {HARD}."})
    elif n > DESKTOP:
        issues.append({"kind": "length", "message": f"{n} characters — desktop search cuts near {DESKTOP}."})
    else:
        good.append(f"{n} characters, inside the {DESKTOP}-character desktop cut.")

    mobile_preview = t
    if n > MOBILE:
        head = t[:MOBILE].rsplit(" ", 1)[0]
        mobile_preview = f"{head}..."
        issues.append({"kind": "mobile", "message": f'Mobile feed shows about "{head}..." — check the subject survives.'})

    caps = [w for w in t.split() if len(w) > 2 and w.isupper()]
    if len(caps) > 2:
        issues.append({"kind": "shouting", "message": f"{len(caps)} all-caps words — two is the ceiling before it reads as spam."})
    elif caps:
        good.append(f"{len(caps)} all-caps word for emphasis.")

    v = [w for w in _title_words(t) if w in TITLE_VAGUE]
    if v:
        issues.append({"kind": "vague", "message": f"{', '.join(sorted(set(v)))} — swap for a number, a name, or a date."})

    nums = re.findall(r"\d[\d,.]*%?", t)
    if nums:
        good.append(f"Carries a concrete figure ({', '.join(nums[:3])}).")
    else:
        issues.append({"kind": "no-number", "message": "No number, date, or name — the most reliable single fix."})

    if t.endswith("?"):
        good.append("Open question in the title.")

    front = [w for w in _title_words(t)[:3] if w not in STOP]
    if not front:
        issues.append({"kind": "front-load", "message": "First three words are filler — move the subject forward."})

    if thumb and thumb.strip():
        tw = set(_title_words(t)) - STOP
        hw = set(_title_words(thumb)) - STOP
        shared = tw & hw
        if shared:
            issues.append({
                "kind": "duplicate",
                "message": f"Thumbnail repeats the title on {', '.join(sorted(shared))} — the thumbnail should say what the title does not.",
            })
        else:
            good.append("Thumbnail and title carry different words.")
        if len(_title_words(thumb)) > 4:
            issues.append({"kind": "thumb-length", "message": f"{len(_title_words(thumb))} words on the thumbnail — 3 is the ceiling at feed size."})

    score = max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return {
        "title": t,
        "thumb": (thumb or "").strip(),
        "chars": n,
        "mobile_preview": mobile_preview,
        "score": score,
        "issues": issues,
        "good": good,
    }


# ---------------------------------------------------------------------------
# yt-plan: weekly launch planner
# ---------------------------------------------------------------------------

def generate_plan(
    niche_name: str,
    weekly_hours: int,
    best_day: str = "Thursday",
    anchor_title: str = "",
    half_made: str = "",
) -> dict[str, Any]:
    hours = max(2, min(60, int(weekly_hours)))
    anchor = anchor_title.strip() or f"Deep-dive tutorial in {niche_name} (8–12 min)"
    cheap_src = half_made.strip() or "Top question / comment or quick screen-record reaction"

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if best_day not in day_order:
        best_day = "Thursday"
    idx = day_order.index(best_day)
    short1_day = day_order[(idx + 1) % 7]
    cheap_day = day_order[(idx + 2) % 7]
    short2_day = day_order[(idx + 4) % 7]
    short3_day = day_order[(idx + 6) % 7]

    anchor_hours = round(hours * 0.55, 1)
    cheap_hours = round(hours * 0.25, 1)
    shorts_hours = round(hours - anchor_hours - cheap_hours, 1)

    rows = [
        {
            "day": best_day,
            "format": "Long-form Anchor (8–12 min)",
            "working_title": anchor,
            "promise": "Delivers one concrete, repeatable win with mid-roll ad structure.",
            "existing": half_made.strip() or "Outline + screen-record assets",
            "hours": anchor_hours,
        },
        {
            "day": short1_day,
            "format": "Short #1 (Cut from Anchor)",
            "working_title": f"The 30-sec hook/mistake from: {anchor[:42]}",
            "promise": "Captures top-of-funnel Shorts traffic and points back to Anchor.",
            "existing": "Clipped directly from Anchor timeline",
            "hours": round(shorts_hours / 3, 1),
        },
        {
            "day": cheap_day,
            "format": "Cheap Upload (4–6 min)",
            "working_title": f"Quick Fix / Breakdown: {cheap_src[:45]}",
            "promise": "Answers one urgent search query with minimal editing.",
            "existing": cheap_src,
            "hours": cheap_hours,
        },
        {
            "day": short2_day,
            "format": "Short #2 (Cut from Anchor)",
            "working_title": "Before vs. After result clip",
            "promise": "Shows the tangible payoff in under 45 seconds.",
            "existing": "Clipped directly from Anchor timeline",
            "hours": round(shorts_hours / 3, 1),
        },
        {
            "day": short3_day,
            "format": "Short #3 (Cut from Anchor)",
            "working_title": "1 tool / setting nobody notices",
            "promise": "High-save micro-tip that drives channel subscriptions.",
            "existing": "Clipped directly from Anchor timeline",
            "hours": round(shorts_hours / 3, 1),
        },
    ]

    drop_first = (
        "Drop the Cheap Upload first if the week goes sideways — protect the Anchor and its 3 Shorts."
        if hours < 10
        else "Drop Short #3 first if editing runs long — protect the Anchor upload on your best day."
    )

    md_lines = [
        f"# Weekly Launch Plan — {niche_name}",
        f"Budget: **{hours} hrs/week** | Anchor Day: **{best_day}**",
        "",
        "| Day | Format | Working Title | One-Sentence Promise | What Exists |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        md_lines.append(f"| {r['day']} | {r['format']} | {r['working_title']} | {r['promise']} | {r['existing']} |")
    md_lines.extend(["", f"**If the week goes wrong:** {drop_first}"])

    return {
        "niche": niche_name,
        "weekly_hours": hours,
        "best_day": best_day,
        "rows": rows,
        "drop_first": drop_first,
        "markdown": "\n".join(md_lines),
    }
