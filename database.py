import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Iterable, Optional


class Database:
	def __init__(self, db_path: Path) -> None:
		self.db_path = db_path
		self._ensure_schema()

	def _ensure_schema(self) -> None:
		with closing(sqlite3.connect(self.db_path)) as conn:
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS items (
					id INTEGER PRIMARY KEY,
					user_id INTEGER NOT NULL,
					item_name TEXT NOT NULL,
					created_at DATETIME DEFAULT CURRENT_TIMESTAMP
				);
				"""
			)
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS reminders (
					id INTEGER PRIMARY KEY,
					user_id INTEGER NOT NULL,
					time DATETIME,
					frequency TEXT
				);
				"""
			)
			conn.commit()

	def add_item(self, user_id: int, item_name: str) -> int:
		with closing(sqlite3.connect(self.db_path)) as conn:
			cur = conn.execute(
				"INSERT INTO items (user_id, item_name) VALUES (?, ?)", (user_id, item_name)
			)
			conn.commit()
			return int(cur.lastrowid)

	def list_items(self, user_id: int, offset: int = 0, limit: int = 20) -> list[tuple[int, str]]:
		with closing(sqlite3.connect(self.db_path)) as conn:
			rows = conn.execute(
				"SELECT id, item_name FROM items WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
				(user_id, limit, offset),
			).fetchall()
			return [(int(r[0]), str(r[1])) for r in rows]

	def count_items(self, user_id: int) -> int:
		with closing(sqlite3.connect(self.db_path)) as conn:
			row = conn.execute(
				"SELECT COUNT(*) FROM items WHERE user_id = ?", (user_id,)
			).fetchone()
			return int(row[0]) if row else 0

	def delete_item(self, user_id: int, item_id: int) -> int:
		with closing(sqlite3.connect(self.db_path)) as conn:
			cur = conn.execute(
				"DELETE FROM items WHERE user_id = ? AND id = ?", (user_id, item_id)
			)
			conn.commit()
			return int(cur.rowcount)

	def clear_items(self, user_id: int) -> int:
		with closing(sqlite3.connect(self.db_path)) as conn:
			cur = conn.execute(
				"DELETE FROM items WHERE user_id = ?", (user_id,)
			)
			conn.commit()
			return int(cur.rowcount)

	def upsert_reminder(self, user_id: int, time: Optional[str], frequency: Optional[str]) -> None:
		with closing(sqlite3.connect(self.db_path)) as conn:
			# simple upsert by replace existing
			conn.execute("DELETE FROM reminders WHERE user_id = ?", (user_id,))
			conn.execute(
				"INSERT INTO reminders (user_id, time, frequency) VALUES (?, ?, ?)",
				(user_id, time, frequency),
			)
			conn.commit()

	def get_reminder(self, user_id: int) -> Optional[tuple[int, int, Optional[str], Optional[str]]]:
		with closing(sqlite3.connect(self.db_path)) as conn:
			row = conn.execute(
				"SELECT id, user_id, time, frequency FROM reminders WHERE user_id = ?",
				(user_id,),
			).fetchone()
			return tuple(row) if row else None
