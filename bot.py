import os
import re
import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Set BOT_TOKEN in the hosting Environment Variables")

bot = Bot(TOKEN)
dp = Dispatcher()
DB = "xuser.db"

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("CREATE TABLE IF NOT EXISTS tracked (user_id INTEGER, username TEXT, UNIQUE(user_id, username))")

def menu():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="Оценить"), KeyboardButton(text="Поиск")],
        [KeyboardButton(text="Сравнение"), KeyboardButton(text="Трекер")],
        [KeyboardButton(text="Профиль"), KeyboardButton(text="Настройки")]
    ], resize_keyboard=True)

def valid_name(name):
    return bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", name))

def score_name(name):
    score = 50
    if 5 <= len(name) <= 10: score += 20
    if "_" not in name: score += 10
    if not re.search(r"\\d", name): score += 10
    if re.search(r"(.)\\1\\1", name): score -= 15
    return max(0, min(100, score))

@dp.message(Command("start"))
async def start(message: Message):
    init_db()
    await message.answer("Привет! Выбери функцию. Проверка оценивает формат и читаемость, но не подтверждает доступность юзернейма.", reply_markup=menu())

@dp.message(F.text == "Оценить")
async def rate(message: Message):
    await message.answer("Отправь юзернейм без @.")

@dp.message(F.text == "Поиск")
async def search(message: Message):
    await message.answer("Отправь юзернейм — проверю формат и дам ссылку t.me.")

@dp.message(F.text == "Сравнение")
async def compare(message: Message):
    await message.answer("Отправь от 2 до 5 юзернеймов через пробел.")

@dp.message(F.text == "Трекер")
async def tracker(message: Message):
    await message.answer("Чтобы добавить юзернейм в личный список, отправь /track username. Автоматического мониторинга и уведомлений пока нет.")

@dp.message(F.text == "Профиль")
async def profile(message: Message):
    await message.answer(f"Твой Telegram ID: {message.from_user.id}")

@dp.message(F.text == "Настройки")
async def settings(message: Message):
    await message.answer("Базовые настройки. Используй меню для перехода между функциями.")

@dp.message(Command("track"))
async def track(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Использование: /track username")
        return
    name = parts[1].strip().lstrip("@")
    if not valid_name(name):
        await message.answer("Неверный формат юзернейма.")
        return
    with sqlite3.connect(DB) as con:
        con.execute("INSERT OR IGNORE INTO tracked VALUES (?, ?)", (message.from_user.id, name))
    await message.answer(f"@{name} добавлен в личный список. Мониторинга пока нет.")

@dp.message()
async def handle_text(message: Message):
    text = (message.text or "").strip()
    if not text or text.startswith("/"): return
    names = [x.lstrip("@") for x in text.split()]
    if len(names) > 1:
        if len(names) > 5:
            await message.answer("Можно сравнить от 2 до 5 юзернеймов.")
            return
        result = [f"@{n}: {score_name(n)}/100" if valid_name(n) else f"{n}: неверный формат" for n in names]
        await message.answer("\\n".join(result))
        return
    name = names[0]
    if not valid_name(name):
        await message.answer("Формат не подходит: 5–32 символа, латинские буквы, цифры и подчёркивание; первый символ — буква.")
        return
    await message.answer(f"@{name}\\nФормат: подходит\\nОценка читаемости: {score_name(name)}/100\\nСсылка: https://t.me/{name}\\n\\nДоступность юзернейма не проверяется.")

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
