"""
Run once to create the Meeting Notes database in your Notion workspace.

Usage:
    python setup_notion.py

After running, copy the NOTION_DATABASE_ID printed at the end into your .env file.
"""
import os
import re
import sys

from dotenv import load_dotenv
from notion_client import Client

load_dotenv()


def extract_page_id(url_or_id: str) -> str:
    # Handle full Notion URLs: extract the 32-char hex ID at the end
    match = re.search(r"([a-f0-9]{32})", url_or_id.replace("-", ""))
    if match:
        raw = match.group(1)
        # Format as UUID
        return f"{raw[:8]}-{raw[8:12]}-{raw[12:16]}-{raw[16:20]}-{raw[20:]}"
    return url_or_id.strip()


def create_database(parent_page_id: str) -> str:
    api_key = os.environ.get("NOTION_API_KEY")
    if not api_key:
        print("ERROR: NOTION_API_KEY not set in .env file.")
        sys.exit(1)

    client = Client(auth=api_key)

    db = client.databases.create(
        parent={"type": "page_id", "page_id": parent_page_id},
        title=[{"type": "text", "text": {"content": "Meeting Notes"}}],
        properties={
            "Name": {"title": {}},
            "Date": {"date": {}},
            "Action Items": {"number": {}},
            "Decisions": {"number": {}},
        },
    )

    return db["id"], db["url"]


def main():
    print("=== Notion Meeting Notes Database Setup ===\n")
    print("1. Open Notion and create or find a page where the database should live.")
    print("2. Copy its URL from the browser address bar.\n")

    raw_input = input("Paste the Notion page URL or ID: ").strip()
    if not raw_input:
        print("No input provided. Exiting.")
        sys.exit(1)

    page_id = extract_page_id(raw_input)
    print(f"\nCreating 'Meeting Notes' database under page {page_id}...")

    try:
        db_id, db_url = create_database(page_id)
    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nTroubleshooting:")
        print("- Make sure your Notion integration has access to that page.")
        print("  (Open the page in Notion → ··· menu → Connections → add your integration)")
        sys.exit(1)

    print(f"\nDatabase created: {db_url}")
    print("\nAdd this line to your .env file:")
    print(f"NOTION_DATABASE_ID={db_id}")


if __name__ == "__main__":
    main()
