import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, Self

from .llm import Message

Effect = Literal["helped", "misled"]
MISLEADS_BEFORE_BLOCK = 2

_SCHEMA = """
CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY,
    statement TEXT NOT NULL,
    project TEXT NOT NULL,
    messages TEXT NOT NULL,
    solved INTEGER NOT NULL,
    feedback TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    learned_in INTEGER NOT NULL REFERENCES episodes(id),
    condition TEXT NOT NULL,
    lesson TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS note_uses (
    note_id INTEGER NOT NULL REFERENCES notes(id),
    episode_id INTEGER NOT NULL REFERENCES episodes(id),
    effect TEXT CHECK (effect IN ('helped', 'misled')),
    PRIMARY KEY (note_id, episode_id)
);
CREATE VIRTUAL TABLE IF NOT EXISTS note_index USING fts5(condition, lesson, tokenize = 'porter unicode61');
"""

_SEARCH = """
SELECT notes.id, notes.condition, notes.lesson,
    (SELECT count(*) FROM note_uses WHERE note_id = notes.id AND effect = 'helped') AS helped,
    (SELECT count(*) FROM note_uses WHERE note_id = notes.id AND effect = 'misled') AS misled
FROM note_index JOIN notes ON notes.id = note_index.rowid
WHERE note_index MATCH ?
ORDER BY bm25(note_index), notes.id
"""


@dataclass(frozen=True)
class Lesson:
    condition: str
    text: str


@dataclass(frozen=True)
class Note:
    id: int
    condition: str
    lesson: str
    helped: int
    misled: int

    @property
    def status(self) -> Literal["candidate", "confirmed", "blocked"]:
        if self.misled >= MISLEADS_BEFORE_BLOCK and self.misled > self.helped:
            return "blocked"
        return "confirmed" if self.helped else "candidate"


@dataclass(frozen=True)
class Episode:
    statement: str
    project: str
    messages: list[Message]
    solved: bool
    feedback: str


class KnowledgeStore:
    def __init__(self, path: Path):
        self._connection = sqlite3.connect(path)
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(_SCHEMA)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._connection.close()

    def search(self, text: str, limit: int) -> list[Note]:
        """Returns the notes that share the most telling words with the text, best first."""
        words = dict.fromkeys(re.findall(r"[^\W_]{3,}", text.casefold()))
        if not words:
            return []
        query = " OR ".join(f'"{word}"' for word in words)
        notes = [Note(*row) for row in self._connection.execute(_SEARCH, (query,))]
        return [note for note in notes if note.status != "blocked"][:limit]

    def add(self, episode: Episode, loaded: dict[int, Effect | None], lessons: list[Lesson]) -> None:
        """Saves a finished task with the notes it used and the lessons learned from it."""
        messages = json.dumps([asdict(message) for message in episode.messages], ensure_ascii=False)
        with self._connection as db:
            episode_id = db.execute(
                "INSERT INTO episodes (statement, project, messages, solved, feedback)"
                " VALUES (?, ?, ?, ?, ?)",
                (episode.statement, episode.project, messages, episode.solved, episode.feedback),
            ).lastrowid
            db.executemany(
                "INSERT INTO note_uses (note_id, episode_id, effect) VALUES (?, ?, ?)",
                [(note_id, episode_id, effect) for note_id, effect in loaded.items()],
            )
            for lesson in lessons:
                note_id = db.execute(
                    "INSERT INTO notes (learned_in, condition, lesson) VALUES (?, ?, ?)",
                    (episode_id, lesson.condition, lesson.text),
                ).lastrowid
                db.execute(
                    "INSERT INTO note_index (rowid, condition, lesson) VALUES (?, ?, ?)",
                    (note_id, lesson.condition, lesson.text),
                )
