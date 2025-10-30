from datetime import datetime
from typing import Optional

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database import Database


class ReminderScheduler:
	def __init__(self, bot: Bot, db: Database) -> None:
		self.bot = bot
		self.db = db
		self.scheduler = AsyncIOScheduler()

	def start(self) -> None:
		if not self.scheduler.running:
			self.scheduler.start()

	def stop(self) -> None:
		if self.scheduler.running:
			self.scheduler.shutdown(wait=False)

	async def send_user_reminder(self, chat_id: int) -> None:
		# Build a voice + text summary of items
		items = self.db.list_items(chat_id, offset=0, limit=100)
		if not items:
			await self.bot.send_message(chat_id, "Пора в магазин. Список пуст.")
			return
		text_items = ", ".join([name for _, name in items])
		await self.bot.send_message(chat_id, f"Пора в магазин. В списке: {text_items}.")

	def schedule_daily(self, chat_id: int, hour: int = 10, minute: int = 0) -> None:
		self.scheduler.add_job(
			self.send_user_reminder, "cron", hour=hour, minute=minute, args=[chat_id]
		)

	def schedule_weekly(self, chat_id: int, day_of_week: str = "sat", hour: int = 12, minute: int = 0) -> None:
		self.scheduler.add_job(
			self.send_user_reminder,
			"cron",
			day_of_week=day_of_week,
			hour=hour,
			minute=minute,
			args=[chat_id],
		)
