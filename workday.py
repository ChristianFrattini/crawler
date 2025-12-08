import requests
import json

#BASE_URL = "https://leerink.wd5.myworkdayjobs.com/wday/cxs/leerinkpartners"
#JOB_URL="https://leerink.wd5.myworkdayjobs.com/en-US/leerinkpartners"
#ORIGIN_URL="https://leerink.wd5.myworkdayjobs.com"

BASE_URL = "https://lbg.wd3.myworkdayjobs.com/wday/cxs/lbg/Undergraduate_careers"
JOB_URL="https://lbg.wd3.myworkdayjobs.com/en-US/Undergraduate_careers"
ORIGIN_URL="https://lbg.wd3.myworkdayjobs.com"
OUTPUT_FILE = "jobs.json"
LIMIT = 20

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.7",
    "Referer": JOB_URL,
    "Origin": ORIGIN_URL,
})


def init_session():
    """Load Workday anonymous cookies (fixes 400 errors)."""
    landing = JOB_URL
    print("Initializing session and loading cookies…")
    session.get(landing)


def fetch_page(offset):
    url = f"{BASE_URL}/jobs"
    # Most Workday career sites expect a POST with a JSON body,
    # not a GET with query parameters. Using the documented pattern:
    #   { "appliedFacets": {}, "limit": LIMIT, "offset": offset, "searchText": "" }
    payload = {
        "appliedFacets": {},
        "limit": LIMIT,
        "offset": offset,
        "searchText": "",
    }

    try:
        response = session.post(url, json=payload)
    except requests.RequestException as e:
        print("\n=== NETWORK ERROR WHILE FETCHING JOB LIST ===")
        print(f"Offset: {offset}")
        print("Error:", e)
        print("=============================================\n")
        return {}

    if response.status_code != 200:
        print("\n=== ERROR RESPONSE FROM WORKDAY (JOB LIST) ===")
        print("Status:", response.status_code)
        print("URL:", response.url)
        print("Headers sent:", session.headers)
        print("Cookies:", session.cookies.get_dict())
        print("Response text:", response.text[:1000])  # print first 1000 chars
        print("==============================================\n")
        return {}

    try:
        return response.json()
    except json.JSONDecodeError as e:
        print("\n=== JSON PARSE ERROR (JOB LIST) ===")
        print("URL:", response.url)
        print("Error:", e)
        print("Response text (truncated):", response.text[:1000])
        print("===================================\n")
        return {}


def fetch_job_details(job_id):
    url = f"{BASE_URL}/job/{job_id}"
    try:
        response = session.get(url)
    except requests.RequestException as e:
        print("\n=== NETWORK ERROR WHILE FETCHING JOB DETAILS ===")
        print("Job ID:", job_id)
        print("Error:", e)
        print("===============================================\n")
        return {}

    if response.status_code != 200:
        print("\n=== ERROR RESPONSE FROM WORKDAY (JOB DETAILS) ===")
        print("Job ID:", job_id)
        print("Status:", response.status_code)
        print("URL:", response.url)
        print("Response text:", response.text[:1000])
        print("================================================\n")
        return {}

    try:
        return response.json()
    except json.JSONDecodeError as e:
        print("\n=== JSON PARSE ERROR (JOB DETAILS) ===")
        print("Job ID:", job_id)
        print("URL:", response.url)
        print("Error:", e)
        print("Response text (truncated):", response.text[:1000])
        print("======================================\n")
        return {}


def scrape_all_jobs():
    all_jobs = []
    offset = 0

    while True:
        print(f"Fetching jobs… offset={offset}")
        data = fetch_page(offset)

        # If we couldn't get valid data, stop the loop
        if not data:
            print("No data returned for this page, stopping.")
            break

        jobs = data.get("jobPostings", [])
        if not jobs:
            break

        for job in jobs:
            job_id = job.get("id")
            print(f" - Fetching job details: {job_id}")
            try:
                details = fetch_job_details(job_id)
            except Exception as e:
                # Catch any truly unexpected error so the scraper keeps running
                print(f"   UNEXPECTED ERROR fetching details for {job_id}: {e}")
                details = {}

            combined = {
                "id": job_id,
                "title": job.get("title"),
                "requisitionId": JOB_URL+job.get("externalPath"),
                "postedOn": job.get("postedOn"),
                "locations": job.get("locations"),
                "summary": job.get("summary"),
                "details": details,
            }
            all_jobs.append(combined)

        offset += len(jobs)

    return all_jobs


def save_to_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    print("Starting Workday scraper…")
    init_session()
    jobs = scrape_all_jobs()
    print(f"Fetched {len(jobs)} jobs.")
    save_to_json(jobs, OUTPUT_FILE)
    print(f"Saved jobs to: {OUTPUT_FILE}")
