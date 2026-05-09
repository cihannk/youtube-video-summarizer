import json
from pathlib import Path


class State:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._data = self._load()

    def _load(self) -> dict:
        if self._path.exists():
            return json.loads(self._path.read_text(encoding="utf-8"))
        return {"processed": [], "failed": [], "attempts": {}}

    def _save(self):
        self._path.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    def is_processed(self, video_id: str) -> bool:
        return (
            video_id in self._data["processed"]
            or video_id in self._data["failed"]
        )

    def mark_processed(self, video_id: str):
        if video_id not in self._data["processed"]:
            self._data["processed"].append(video_id)
        self._data["attempts"].pop(video_id, None)
        self._save()

    def mark_failed(self, video_id: str):
        if video_id not in self._data["failed"]:
            self._data["failed"].append(video_id)
        self._data["attempts"].pop(video_id, None)
        self._save()

    def increment_attempts(self, video_id: str) -> int:
        count = self._data["attempts"].get(video_id, 0) + 1
        self._data["attempts"][video_id] = count
        self._save()
        return count
