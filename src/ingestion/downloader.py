import os
import json
import time
import requests
import logging
from dotenv import load_dotenv
from pathlib import Path

# --- Configuration ---
load_dotenv()

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO_OWNER = "langchain-ai"
REPO_NAME = "langchain"
ISSUES_TO_FETCH = 50 

RAW_DATA_DIR = Path("data/raw")
OUTPUT_FILE = RAW_DATA_DIR / "langchain_raw_issues.json"

def get_headers():
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"
    else:
        logger.warning("No GITHUB_TOKEN found in .env. API rate limits will be very strict (60 req/hr).")
    return headers

def download_issues():
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Starting download: Last {ISSUES_TO_FETCH} closed issues from {REPO_OWNER}/{REPO_NAME}...")

    # 1. Fetch Issues using Search API (filters out PRs server-side)
    search_url = "https://api.github.com/search/issues"
    query = f"repo:{REPO_OWNER}/{REPO_NAME} is:issue is:closed"
    
    params = {
        "q": query,
        "sort": "updated",
        "order": "desc",
        "per_page": ISSUES_TO_FETCH
    }

    try:
        response = requests.get(search_url, headers=get_headers(), params=params)
        response.raise_for_status()
        
        # Search API returns results in an 'items' key
        data = response.json()
        total_count = data.get("total_count", 0)
        issues = data.get("items", [])
        
        logger.info(f"Search Query Successful. Found {total_count} total matches.")
        logger.info(f"Processing the top {len(issues)} issues from the search results.")

    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to search issues: {e}")
        return

    # 2. Fetch Comments for each Issue
    issues_with_comments = []
    
    for i, issue in enumerate(issues, 1):
        issue_number = issue['number']
        comment_count = issue.get('comments', 0)
        
        logger.info(f"[{i}/{len(issues)}] Processing Issue #{issue_number}: '{issue['title'][:30]}...' ({comment_count} comments)")

        if comment_count > 0:
            comments_url = issue["comments_url"]
            try:
                c_resp = requests.get(comments_url, headers=get_headers())
                if c_resp.status_code == 200:
                    issue["comments_data"] = c_resp.json()
                    logger.debug(f"   -> Fetched {len(issue['comments_data'])} comments.")
                else:
                    logger.warning(f"   -> Failed to fetch comments (Status: {c_resp.status_code})")
                    issue["comments_data"] = []
            except Exception as e:
                logger.error(f"   -> Error fetching comments: {e}")
                issue["comments_data"] = []
        else:
            issue["comments_data"] = []
            logger.debug("   -> No comments to fetch.")

        issues_with_comments.append(issue)

    # 3. Save to Disk
    try:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(issues_with_comments, f, indent=2)
        logger.info(f"✅ Successfully saved {len(issues_with_comments)} issues to {OUTPUT_FILE}")
    except IOError as e:
        logger.error(f"Failed to write output file: {e}")

if __name__ == "__main__":
    download_issues()