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
CREATE TABLE IF NOT EXISTS contexts (
    id INTEGER PRIMARY KEY,
    description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    context_id INTEGER REFERENCES contexts(id),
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

_SELECT_NOTES = """
SELECT notes.id, notes.condition, notes.lesson,
    (SELECT count(*) FROM note_uses WHERE note_id = notes.id AND effect = 'helped') AS helped,
    (SELECT count(*) FROM note_uses WHERE note_id = notes.id AND effect = 'misled') AS misled
FROM notes LEFT JOIN (SELECT rowid, rank FROM note_index WHERE note_index MATCH ?) AS hits
    ON hits.rowid = notes.id
"""
_SEARCH = _SELECT_NOTES + "WHERE hits.rank IS NOT NULL ORDER BY hits.rank, notes.id"
_IN_CONTEXT = _SELECT_NOTES + "WHERE notes.context_id = ? ORDER BY hits.rank IS NULL, hits.rank, notes.id"


@dataclass(frozen=True)
class Lesson:
    condition: str
    text: str


@dataclass(frozen=True)
class Context:
    id: int
    description: str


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
        return self._select(_SEARCH, (_match_any_word(text),), limit)

    def in_context(self, context_id: int, text: str, limit: int) -> list[Note]:
        """Like search, but only in one context and notes without a shared word come last."""
        return self._select(_IN_CONTEXT, (_match_any_word(text), context_id), limit)

    def contexts(self) -> list[Context]:
        return [Context(*row) for row in self._connection.execute("SELECT id, description FROM contexts")]

    def add_context(self, description: str) -> int:
        with self._connection as db:
            return db.execute("INSERT INTO contexts (description) VALUES (?)", (description,)).lastrowid

    def add(
        self,
        episode: Episode,
        loaded: dict[int, Effect | None],
        lessons: list[Lesson],
        context_id: int | None = None,
    ) -> None:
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
                    "INSERT INTO notes (learned_in, context_id, condition, lesson) VALUES (?, ?, ?, ?)",
                    (episode_id, context_id, lesson.condition, lesson.text),
                ).lastrowid
                db.execute(
                    "INSERT INTO note_index (rowid, condition, lesson) VALUES (?, ?, ?)",
                    (note_id, lesson.condition, lesson.text),
                )

    def _select(self, query: str, parameters: tuple[str | int, ...], limit: int) -> list[Note]:
        notes = [Note(*row) for row in self._connection.execute(query, parameters)]
        return [note for note in notes if note.status != "blocked"][:limit]


def _match_any_word(text: str) -> str:
    words = dict.fromkeys(re.findall(r"[^\W_]{3,}", text.casefold()))
    return " OR ".join(f'"{word}"' for word in words) or '""'
