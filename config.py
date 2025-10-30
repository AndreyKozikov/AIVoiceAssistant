import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
	telegram_bot_token: str
	openai_api_key: str | None
	database_path: Path
	cache_dir: Path
	data_dir: Path

	@staticmethod
	def load() -> "Settings":
		from dotenv import load_dotenv

		load_dotenv()
		project_root = Path(__file__).parent
		data_dir = project_root.joinpath("data")
		cache_dir = project_root.joinpath("cache")
		data_dir.mkdir(parents=True, exist_ok=True)
		cache_dir.mkdir(parents=True, exist_ok=True)
		return Settings(
			telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
			openai_api_key=os.getenv("OPENAI_API_KEY"),
			database_path=project_root.joinpath("data", "bot.db"),
			cache_dir=cache_dir,
			data_dir=data_dir,
		)


settings = Settings.load()


def require_bot_token() -> str:
	if not settings.telegram_bot_token:
		raise RuntimeError(
			"TELEGRAM_BOT_TOKEN is not set. Put it in environment or .env file."
		)
	return settings.telegram_bot_token
