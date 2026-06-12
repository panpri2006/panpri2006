import requests


class FirefliesClient:
    API_URL = "https://api.fireflies.ai/graphql"

    def __init__(self, api_key: str):
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def list_transcripts(self, limit: int = 10) -> list[dict]:
        query = """
        query ListTranscripts($limit: Int) {
          transcripts(limit: $limit) {
            id
            title
            date
            duration
            participants
          }
        }
        """
        r = requests.post(
            self.API_URL,
            json={"query": query, "variables": {"limit": limit}},
            headers=self.headers,
        )
        r.raise_for_status()
        return r.json()["data"]["transcripts"]

    def get_latest_transcript_id(self) -> str:
        transcripts = self.list_transcripts(limit=1)
        if not transcripts:
            raise ValueError("No transcripts found in Fireflies account.")
        return transcripts[0]["id"]

    def get_transcript(self, transcript_id: str) -> dict:
        query = """
        query GetTranscript($id: String!) {
          transcript(id: $id) {
            id
            title
            date
            duration
            participants
            sentences {
              text
              speaker_name
            }
          }
        }
        """
        r = requests.post(
            self.API_URL,
            json={"query": query, "variables": {"id": transcript_id}},
            headers=self.headers,
        )
        r.raise_for_status()

        data = r.json()
        if "errors" in data:
            raise ValueError(f"Fireflies API error: {data['errors']}")

        t = data["data"]["transcript"]
        sentences = t.get("sentences") or []
        transcript_text = "\n".join(
            f"{s['speaker_name']}: {s['text']}" for s in sentences
        )

        return {
            "title": t["title"],
            "date": t.get("date"),
            "participants": t.get("participants", []),
            "transcript_text": transcript_text or "[No transcript text available]",
        }
