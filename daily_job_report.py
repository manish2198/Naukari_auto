#!/usr/bin/env python3
"""Score manually collected job listings against the configured resume profile.

This script does not log in to Naukri, scrape logged-in pages, bypass bot checks,
or submit applications. Add reviewed listings to data/jobs.csv.
"""
import csv
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
IST = ZoneInfo("Asia/Kolkata")


def norm(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def has_phrase(text, phrase):
    return f" {norm(phrase)} " in f" {norm(text)} "


def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def identity(job):
    url = (job.get("url") or "").split("?")[0].strip().lower()
    if url:
        return url.rstrip("/")
    raw = "|".join(norm(job.get(k, "")) for k in ("title", "company", "location"))
    return hashlib.sha256(raw.encode()).hexdigest()


def score(job, profile):
    title = job.get("title", "")
    searchable = " ".join(job.get(k, "") for k in ("title", "skills", "description"))
    reasons = []
    if any(has_phrase(title, term) for term in profile["role_terms"]):
        title_points = 30
        reasons.append("Relevant QA/automation title")
    elif has_phrase(title, "qa") or has_phrase(title, "test engineer"):
        title_points = 15
        reasons.append("Related QA/test title")
    else:
        title_points = 0

    total_weight = sum(int(s["weight"]) for s in profile["skills"])
    matched = []
    weight = 0
    for item in profile["skills"]:
        if any(has_phrase(searchable, alias) for alias in item["aliases"]):
            matched.append(item["name"])
            weight += int(item["weight"])
    skill_points = round(50 * weight / total_weight) if total_weight else 0
    if matched:
        reasons.append("Skills: " + ", ".join(matched[:8]))

    candidate_years = int(profile.get("experience_years", 5))
    def years(key):
        m = re.search(r"\d+", str(job.get(key, "")))
        return int(m.group()) if m else None
    low, high = years("min_experience"), years("max_experience")
    if low is not None and low > candidate_years:
        exp_points = 0
        reasons.append("Minimum experience exceeds profile")
    elif high is not None and high < candidate_years:
        exp_points = 0
        reasons.append("Advertised range may be too junior")
    elif low is None and high is None:
        exp_points = 4
    else:
        exp_points = 10
        reasons.append("Experience range compatible")

    loc = norm(job.get("location", ""))
    location_match = any(norm(x) in loc or loc in norm(x)
                         for x in profile["locations"] if norm(x))
    location_points = 10 if location_match else 0
    if location_match:
        reasons.append("Preferred location")

    total = min(100, title_points + skill_points + exp_points + location_points)
    fit = "Strong" if total >= 70 else "Good" if total >= 50 else "Review"
    return total, fit, reasons


def search_url(title, location):
    return "https://www.naukri.com/jobs?keyword=" + quote(title) + "&location=" + quote(location)


def main():
    profile = read_json(ROOT / "config/profile.json", {})
    seen_path = ROOT / "data/seen_jobs.json"
    seen = read_json(seen_path, {})
    jobs_path = ROOT / "data/jobs.csv"
    with jobs_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"title", "company", "location", "url"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError("CSV missing columns: " + ", ".join(sorted(missing)))
        jobs = [dict(row) for row in reader if (row.get("title") or "").strip()]

    today = datetime.now(IST).date().isoformat()
    ranked, new_count = [], 0
    for job in jobs:
        key = identity(job)
        is_new = key not in seen
        if is_new:
            seen[key] = today
            new_count += 1
        points, fit, reasons = score(job, profile)
        ranked.append({**job, "score": points, "fit": fit,
                       "is_new": is_new, "reasons": reasons,
                       "first_seen": seen[key]})
    ranked.sort(key=lambda x: (x["score"], x["is_new"]), reverse=True)

    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    seen_path.write_text(json.dumps(seen, indent=2) + "\\n", encoding="utf-8")
    lines = [
        f"# Daily QA Job Shortlist — {today}", "",
        f"Profile: **{profile['candidate_title']}** · **{profile['experience_years']}+ years**", "",
        "## Summary", "",
        f"- Imported listings: **{len(jobs)}**",
        f"- Newly seen listings: **{new_count}**",
        f"- Strong matches (70+): **{sum(x['score'] >= 70 for x in ranked)}**", "",
        "> This report scores listings in data/jobs.csv. It does not fetch listings from Naukri or submit applications.", "",
        "## Ranked listings", ""
    ]
    if ranked:
        lines += ["| Score | Fit | New | Role | Company | Location | Link |",
                  "|---:|---|---|---|---|---|---|"]
        for j in ranked[:100]:
            url = (j.get("url") or "").strip()
            link = f"[Open job]({url})" if url.startswith("https://") else "—"
            vals = [str(j["score"]), j["fit"], "Yes" if j["is_new"] else "No",
                    j.get("title", ""), j.get("company", ""), j.get("location", ""), link]
            lines.append("| " + " | ".join(v.replace("|", "\\\\|").replace("\\n", " ") for v in vals) + " |")
    else:
        lines += ["No listings imported yet. Open the search links below, review postings, and add suitable jobs to data/jobs.csv."]
    lines += ["", "## Naukri search links", ""]
    for title in profile["search_titles"]:
        lines += [f"### {title}", ""]
        for location in profile["locations"]:
            lines.append(f"- [{location}]({search_url(title, location)})")
        lines.append("")
    lines += [
        "## Review process", "",
        "1. Open a search link and apply the 5+ years experience filter.",
        "2. Verify the role, employer, location, and application URL yourself.",
        "3. Add suitable postings to data/jobs.csv; separate skills with semicolons.",
        "4. Run the workflow again or wait for tomorrow's scheduled run.",
        "",
        "You review and submit every application yourself on Naukri.", ""
    ]
    report = "\\n".join(lines)
    (out / "latest.md").write_text(report, encoding="utf-8")
    (out / f"{today}-ranked-jobs.md").write_text(report, encoding="utf-8")
    columns = ["score", "fit", "is_new", "title", "company", "location",
               "min_experience", "max_experience", "skills", "url", "posted_date", "first_seen"]
    with (out / f"{today}-ranked-jobs.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for job in ranked:
            writer.writerow({**job, "is_new": "yes" if job["is_new"] else "no"})
    print(f"Report generated. Ranked {len(ranked)} imported jobs.")


if __name__ == "__main__":
    main()
