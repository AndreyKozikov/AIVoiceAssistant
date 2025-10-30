from typing import Optional

from aiogram import Router, types, F
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database import Database
from voice_utils import text_to_speech_to_mp3, mp3_to_ogg_opus, speech_to_text_from_ogg


class AddItemStates(StatesGroup):
	waiting_voice = State()


router = Router()


def main_menu_kb() -> InlineKeyboardMarkup:
	buttons = [
		[InlineKeyboardButton(text="🎙 Добавить покупку", callback_data="add")],
		[InlineKeyboardButton(text="🛒 Мой список", callback_data="list:p=1")],
		[InlineKeyboardButton(text="🗑 Очистить всё", callback_data="clear:confirm")],
		[InlineKeyboardButton(text="🔔 Напоминание", callback_data="reminder:menu")],
	]
	return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_menu_kb() -> InlineKeyboardMarkup:
	return InlineKeyboardMarkup(
		inline_keyboard=[[InlineKeyboardButton(text="◀️ Назад", callback_data="back:menu")]]
	)


def list_kb(items: list[tuple[int, str]], page: int, total_pages: int) -> InlineKeyboardMarkup:
	rows: list[list[InlineKeyboardButton]] = []
	for item_id, name in items:
		rows.append([
			InlineKeyboardButton(text=f"✅ {name}", callback_data=f"del:id={item_id}")
		])
	nav: list[InlineKeyboardButton] = []
	if page > 1:
		nav.append(InlineKeyboardButton(text="◀️ Пред", callback_data=f"list:p={page-1}"))
	if page < total_pages:
		nav.append(InlineKeyboardButton(text="След ▶️", callback_data=f"list:p={page+1}"))
	if nav:
		rows.append(nav)
	rows.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back:menu")])
	return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(CommandStart())
async def on_start(message: types.Message) -> None:
	await message.answer(
		"Привет! Я голосовой ассистент покупок.", reply_markup=main_menu_kb()
	)


@router.callback_query(F.data == "back:menu")
async def on_back_menu(callback: types.CallbackQuery) -> None:
	await callback.message.edit_text("Главное меню:", reply_markup=main_menu_kb())
	await callback.answer()


@router.callback_query(F.data == "add")
async def on_add_clicked(callback: types.CallbackQuery, state: FSMContext) -> None:
	await callback.message.answer(
		"Скажи, что нужно добавить? Отправь голосовое сообщение.",
		reply_markup=back_menu_kb(),
	)
	await state.set_state(AddItemStates.waiting_voice)
	await callback.answer()


@router.message(AddItemStates.waiting_voice, F.voice)
async def on_voice_add(message: types.Message, state: FSMContext, db: Database) -> None:
	voice = message.voice
	file = await message.bot.get_file(voice.file_id)
	ogg_path = await message.bot.download_file(file.file_path)
	# aiogram returns a BinaryIO; ensure path on disk
	if hasattr(ogg_path, "name"):
		from pathlib import Path

		file_path = Path(ogg_path.name)
	else:
		await message.answer("Не удалось получить файл. Попробуй еще раз.")
		return

	text = speech_to_text_from_ogg(file_path)
	if not text:
		await message.answer("Не расслышал. Повтори, пожалуйста.")
		return

	db.add_item(user_id=message.from_user.id, item_name=text)
	confirm = f"Добавил в список: {text}."
	await message.answer(confirm)
	mp3 = text_to_speech_to_mp3(message.from_user.id, confirm)
	ogg = mp3_to_ogg_opus(mp3)
	await message.answer_voice(types.FSInputFile(str(ogg)))
	await state.clear()


@router.callback_query(F.data.startswith("list:p="))
async def on_list(callback: types.CallbackQuery, db: Database) -> None:
	page_str = callback.data.split("=", 1)[1]
	page = max(1, int(page_str) if page_str.isdigit() else 1)
	per_page = 10
	count = db.count_items(callback.from_user.id)
	total_pages = max(1, (count + per_page - 1) // per_page)
	page = min(page, total_pages)
	offset = (page - 1) * per_page
	items = db.list_items(callback.from_user.id, offset=offset, limit=per_page)
	if not items:
		await callback.message.edit_text("Список пуст.", reply_markup=back_menu_kb())
		await callback.answer()
		return
	await callback.message.edit_text(
		"🛒 Мой список:", reply_markup=list_kb(items, page, total_pages)
	)
	await callback.answer()


@router.callback_query(F.data.startswith("del:id="))
async def on_delete_item(callback: types.CallbackQuery, db: Database) -> None:
	item_id_str = callback.data.split("=", 1)[1]
	try:
		item_id = int(item_id_str)
	except ValueError:
		await callback.answer("Некорректный ID", show_alert=True)
		return
	db.delete_item(callback.from_user.id, item_id)
	await callback.answer("Удалено")
	# refresh current page
	return await on_list(callback, db)


@router.callback_query(F.data == "clear:confirm")
async def on_clear_confirm(callback: types.CallbackQuery) -> None:
	kb = InlineKeyboardMarkup(
		inline_keyboard=[
			[
				InlineKeyboardButton(text="Да", callback_data="clear:yes"),
				InlineKeyboardButton(text="Нет", callback_data="clear:no"),
			],
			[InlineKeyboardButton(text="◀️ Назад", callback_data="back:menu")],
		]
	)
	await callback.message.edit_text(
		"Ты уверен, что хочешь удалить весь список?", reply_markup=kb
	)
	await callback.answer()


@router.callback_query(F.data == "clear:no")
async def on_clear_no(callback: types.CallbackQuery) -> None:
	await callback.message.edit_text("Главное меню:", reply_markup=main_menu_kb())
	await callback.answer("Отмена")


@router.callback_query(F.data == "clear:yes")
async def on_clear_yes(callback: types.CallbackQuery, db: Database) -> None:
	db.clear_items(callback.from_user.id)
	text = "Список покупок очищен."
	await callback.message.edit_text(text, reply_markup=main_menu_kb())
	mp3 = text_to_speech_to_mp3(callback.from_user.id, text)
	ogg = mp3_to_ogg_opus(mp3)
	await callback.message.answer_voice(types.FSInputFile(str(ogg)))
	await callback.answer("Готово")
