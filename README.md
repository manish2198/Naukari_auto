# Naukari_auto — Daily QA Job Shortlist

A scheduled GitHub Actions helper that creates Naukri search links and ranks job listings you add to a CSV against your QA Automation Engineer resume profile.

## Features

- Daily run at 08:00 India Standard Time (02:30 UTC), plus manual trigger.
- Search links for QA Automation Engineer, SDET, Automation Test Engineer, and API Test Engineer roles.
- Pune, Hyderabad, Bengaluru, and Remote locations.
- Weighted matching for Selenium, Java, Playwright, JavaScript, Python, Robot Framework, API testing, REST Assured, Postman, TestNG, Jenkins, SQL, Jira, POM, and testing methods.
- Duplicate tracking by job URL.
- Markdown and CSV reports saved in the repository and uploaded as a GitHub Actions artifact.

## Important

This repository does not sign in to Naukri, scrape logged-in pages, bypass CAPTCHA/OTP/bot checks, or submit applications. It is a daily search-and-review assistant. You decide which jobs are suitable and submit applications yourself.

Naukri advertises its own NEO Auto Apply feature through Naukri360 Pro. Check its current details directly if you want an official auto-apply option:
https://www.naukri.com/naukri360/neo-auto-apply-job-agent

## Setup

1. Add these files to your repository's `main` branch.
2. In GitHub, open **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**.
3. Ensure Actions are enabled.
4. Open **Actions → Daily QA Job Shortlist → Run workflow** for the first run.
5. Read `reports/latest.md` or download the `daily-qa-job-shortlist` artifact.

No Naukri email/password secrets are required for this version. Do not commit credentials or send them in chat.

## Add listings

The `data/jobs.csv` file contains the header row. Add reviewed jobs with these columns:

`title,company,location,min_experience,max_experience,skills,description,url,posted_date`

Separate multiple skills with semicolons. Leave experience values blank if the job posting does not specify them. The next run scores the listings and marks URLs already seen.

## Local test

Python 3.11+:

```bash
python -m unittest discover -s tests
python scripts/daily_job_report.py
```

Only Python's standard library is used.
