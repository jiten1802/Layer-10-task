import json
import logging
from pathlib import Path
from datetime import datetime
from src.schema.models import BaseArtifact

# Setup Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

RAW_FILE = Path("data/raw/langchain_raw_issues.json")
PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "parsed_artifacts.json"

def parse_raw_corpus():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    if not RAW_FILE.exists():
        logger.error(f"Raw data file not found: {RAW_FILE}")
        return
        
    logger.info(f"Loading raw data from {RAW_FILE}...")
    
    with open(RAW_FILE, "r", encoding="utf-8") as f:
        raw_issues = json.load(f)
        
    artifacts = []
    
    for issue in raw_issues:
        issue_number = issue['number']
        issue_id = f"issue_{issue_number}"
        
        # 1. Issue Body Artifact
        body_content = issue.get("body") or "*No description provided.*"
        full_content = f"Title: {issue['title']}\n\n{body_content}"
        
        artifacts.append(BaseArtifact(
            artifact_id=issue_id,
            source_type="github_issue",
            source_url=issue["html_url"],
            author=issue["user"]["login"],
            timestamp=datetime.strptime(issue["created_at"], "%Y-%m-%dT%H:%M:%SZ"),
            content=full_content,
            parent_id=None
        ))
        
        # 2. Comment Artifacts
        comments = issue.get("comments_data", [])
        for comment in comments:
            artifacts.append(BaseArtifact(
                artifact_id=f"comment_{comment['id']}",
                source_type="github_comment",
                source_url=comment["html_url"],
                author=comment["user"]["login"],
                timestamp=datetime.strptime(comment["created_at"], "%Y-%m-%dT%H:%M:%SZ"),
                content=comment.get("body") or "",
                parent_id=issue_id
            ))
            
    # Save
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        # Convert Pydantic models to JSON-serializable dicts
        json.dump([a.model_dump(mode='json') for a in artifacts], f, indent=2)
        
    logger.info(f"✅ Parsed {len(raw_issues)} issues into {len(artifacts)} artifacts.")
    logger.info(f"Saved processed data to {OUTPUT_FILE}")

if __name__ == "__main__":
    parse_raw_corpus()