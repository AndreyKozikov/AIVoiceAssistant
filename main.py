import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import require_bot_token, settings
from database import Database
from handlers import router
from scheduler import ReminderScheduler


async def main() -> None:
	logging.basicConfig(level=logging.INFO)
	bot = Bot(token=require_bot_token())
	dp = Dispatcher(storage=MemoryStorage())

	# Dependencies
	db = Database(settings.database_path)
	scheduler = ReminderScheduler(bot=bot, db=db)
	scheduler.start()

	dp['db'] = db
	dp['scheduler'] = scheduler

	# Include router
	dp.include_router(router)

	# Start polling
	await dp.start_polling(bot)


if __name__ == "__main__":
	asyncio.run(main())
