"""
data_store.py — Simple JSON-based persistent storage
=====================================================
Stores issues in a local JSON file.
In production, replace with PostgreSQL/MongoDB.
"""
import json, os


class DataStore:
    def __init__(self, filepath: str):
        self.filepath = filepath
        self._data = []
        self._counter = 0
        self._load()

    def _load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r") as f:
                    self._data = json.load(f)
                    if self._data:
                        self._counter = max(i["id"] for i in self._data)
            except Exception:
                self._data = []

    def _save(self):
        with open(self.filepath, "w") as f:
            json.dump(self._data, f, indent=2)

    def next_id(self) -> int:
        self._counter += 1
        return self._counter

    def add(self, issue: dict):
        self._data.append(issue)
        self._save()

    def all(self) -> list:
        return list(self._data)

    def get(self, issue_id: int) -> dict | None:
        for i in self._data:
            if i["id"] == issue_id:
                return i
        return None

    def update(self, issue: dict):
        for idx, i in enumerate(self._data):
            if i["id"] == issue["id"]:
                self._data[idx] = issue
                self._save()
                return
