import hashlib
from pathlib import Path
from typing import Optional

from gtts import gTTS
from pydub import AudioSegment

from config import settings


def _hash_text(user_id: int, text: str) -> str:
	payload = f"{user_id}:{text}".encode("utf-8")
	return hashlib.sha1(payload).hexdigest()


def text_to_speech_to_mp3(user_id: int, text: str) -> Path:
	user_dir = settings.cache_dir.joinpath("tts", str(user_id))
	user_dir.mkdir(parents=True, exist_ok=True)
	key = _hash_text(user_id, text)
	mp3_path = user_dir.joinpath(f"{key}.mp3")
	if not mp3_path.exists():
		tts = gTTS(text=text, lang="ru")
		tts.save(str(mp3_path))
	return mp3_path


def mp3_to_ogg_opus(mp3_path: Path) -> Path:
	audio = AudioSegment.from_file(mp3_path, format="mp3")
	ogg_path = mp3_path.with_suffix(".ogg")
	audio.export(
		ogg_path,
		format="ogg",
		codec="libopus",
		bitrate="48k",
	)
	return ogg_path


def ogg_opus_to_mp3(ogg_path: Path) -> Path:
	audio = AudioSegment.from_file(ogg_path, format="ogg")
	mp3_path = ogg_path.with_suffix(".mp3")
	audio.export(mp3_path, format="mp3", bitrate="64k")
	return mp3_path


def speech_to_text_from_ogg(ogg_file: Path) -> Optional[str]:
	# Use OpenAI Whisper API if API key is present
	if not settings.openai_api_key:
		return None
	try:
		from openai import OpenAI
		client = OpenAI(api_key=settings.openai_api_key)
		# Convert to mp3 to ensure supported format
		mp3_path = ogg_opus_to_mp3(ogg_file)
		with open(mp3_path, "rb") as f:
			resp = client.audio.transcriptions.create(
				model="gpt-4o-transcribe",
				file=f,
				language="ru",
			)
			text = getattr(resp, "text", None)
			return text or None
	except Exception:
		return None
