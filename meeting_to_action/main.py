#!/usr/bin/env python3
"""
Meeting to Action Agent
-----------------------
Reads a meeting transcript (from Fireflies or a local file),
extracts decisions and action items via Claude,
and creates a structured page in your Notion database.

Usage examples:
    python main.py --latest                          # process latest Fireflies transcript
    python main.py --transcript-id <fireflies_id>   # specific Fireflies transcript
    python main.py --file transcript.txt             # local transcript file
    python main.py --list                            # list recent Fireflies transcripts
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()

console = Console()


def require_env(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        console.print(f"[red]ERROR:[/red] {key} is not set. Add it to your .env file.")
        sys.exit(1)
    return value


def cmd_list():
    from clients.fireflies import FirefliesClient

    ff = FirefliesClient(require_env("FIREFLIES_API_KEY"))
    console.print("[cyan]Fetching recent Fireflies transcripts...[/cyan]")
    transcripts = ff.list_transcripts(limit=10)

    table = Table(title="Recent Transcripts", show_lines=True)
    table.add_column("ID", style="dim", no_wrap=True)
    table.add_column("Title")
    table.add_column("Date")
    table.add_column("Participants")

    for t in transcripts:
        participants = str(len(t.get("participants") or []))
        table.add_row(t["id"], t["title"], t.get("date", "—")[:10], participants)

    console.print(table)
    console.print("\nRun with: [bold]python main.py --transcript-id <ID>[/bold]")


def process(transcript_text: str, title: str):
    from agent import extract_meeting_intelligence
    from clients.notion import NotionClient

    console.print(f"[green]Processing:[/green] {title or 'Untitled Meeting'}")
    console.print("[cyan]Extracting decisions, action items, and summary via Claude...[/cyan]")

    result = extract_meeting_intelligence(transcript_text, title_hint=title)

    console.print(
        f"  Found [bold]{len(result.get('action_items', []))}[/bold] action items, "
        f"[bold]{len(result.get('decisions', []))}[/bold] decisions"
    )

    console.print("[cyan]Creating Notion page...[/cyan]")
    notion = NotionClient(
        require_env("NOTION_API_KEY"),
        require_env("NOTION_DATABASE_ID"),
    )
    page_url = notion.create_meeting_page(result)

    console.print(
        Panel(
            f"[bold green]Done![/bold green]\n\n"
            f"Meeting:      {result['title']}\n"
            f"Action Items: {len(result.get('action_items', []))}\n"
            f"Decisions:    {len(result.get('decisions', []))}\n"
            f"Attendees:    {', '.join(result.get('attendees', [])) or '—'}\n\n"
            f"[blue underline]{page_url}[/blue underline]",
            title="Meeting to Action",
            border_style="green",
        )
    )


def main():
    parser = argparse.ArgumentParser(
        description="Convert meeting transcripts into structured Notion pages."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--latest", action="store_true", help="Process the latest Fireflies transcript"
    )
    group.add_argument(
        "--transcript-id", metavar="ID", help="Process a specific Fireflies transcript by ID"
    )
    group.add_argument(
        "--file", metavar="PATH", help="Process a local transcript file (.txt, .vtt, .md)"
    )
    group.add_argument(
        "--list", action="store_true", help="List recent Fireflies transcripts"
    )
    args = parser.parse_args()

    if args.list:
        cmd_list()
        return

    if args.file:
        path = Path(args.file)
        if not path.exists():
            console.print(f"[red]ERROR:[/red] File not found: {args.file}")
            sys.exit(1)
        transcript_text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").replace("-", " ").title()
        process(transcript_text, title)

    else:
        from clients.fireflies import FirefliesClient

        ff = FirefliesClient(require_env("FIREFLIES_API_KEY"))

        if args.latest:
            console.print("[cyan]Fetching latest Fireflies transcript...[/cyan]")
            transcript_id = ff.get_latest_transcript_id()
        else:
            transcript_id = args.transcript_id

        console.print(f"[cyan]Fetching transcript {transcript_id}...[/cyan]")
        data = ff.get_transcript(transcript_id)
        process(data["transcript_text"], data["title"])


if __name__ == "__main__":
    main()
