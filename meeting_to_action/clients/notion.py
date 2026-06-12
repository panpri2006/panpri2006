from notion_client import Client


class NotionClient:
    def __init__(self, api_key: str, database_id: str):
        self.client = Client(auth=api_key)
        self.database_id = database_id

    def create_meeting_page(self, data: dict) -> str:
        properties = {
            "Name": {"title": [{"text": {"content": data["title"]}}]},
            "Action Items": {"number": len(data.get("action_items", []))},
            "Decisions": {"number": len(data.get("decisions", []))},
        }

        if data.get("date"):
            try:
                properties["Date"] = {"date": {"start": data["date"][:10]}}
            except (TypeError, IndexError):
                pass

        children = self._build_page_blocks(data)

        response = self.client.pages.create(
            parent={"database_id": self.database_id},
            properties=properties,
            children=children,
        )
        return response["url"]

    def _build_page_blocks(self, data: dict) -> list:
        blocks = []

        # Summary
        blocks.append(_heading("Summary"))
        blocks.append(_paragraph(data.get("summary", "")))

        # Key Topics
        if data.get("key_topics"):
            blocks.append(_heading("Key Topics"))
            for topic in data["key_topics"]:
                blocks.append(_bullet(topic))

        # Decisions
        if data.get("decisions"):
            blocks.append(_heading("Decisions"))
            for d in data["decisions"]:
                text = d["decision"]
                if d.get("context"):
                    text += f" — {d['context']}"
                blocks.append(_bullet(text))

        # Action Items (checkboxes)
        if data.get("action_items"):
            blocks.append(_heading("Action Items"))
            for item in data["action_items"]:
                priority = item.get("priority", "Medium")
                owner = item.get("owner", "Unassigned")
                due = f" · due {item['due']}" if item.get("due") else ""
                content = f"[{priority}] {item['task']} → {owner}{due}"
                blocks.append(_todo(content))

        # Attendees
        if data.get("attendees"):
            blocks.append(_heading("Attendees"))
            blocks.append(_paragraph(", ".join(data["attendees"])))

        return blocks


# --- block helpers ---

def _heading(text: str) -> dict:
    return {
        "object": "block",
        "type": "heading_2",
        "heading_2": {"rich_text": [{"text": {"content": text}}]},
    }


def _paragraph(text: str) -> dict:
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"text": {"content": text}}]},
    }


def _bullet(text: str) -> dict:
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [{"text": {"content": text}}]},
    }


def _todo(text: str) -> dict:
    return {
        "object": "block",
        "type": "to_do",
        "to_do": {
            "rich_text": [{"text": {"content": text}}],
            "checked": False,
        },
    }
