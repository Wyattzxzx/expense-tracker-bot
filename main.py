print("Expense Tracker Bot")
print("My first Python project!")

import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv


# Загружаем настройки из .env
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")


# Создаем диспетчер
dp = Dispatcher()


# Обработчик команды /start
@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Привет! 👋\n\n"
        "Я Expense Tracker Bot — бот для учета расходов.\n\n"
        "Скоро я помогу тебе контролировать личные финансы! 💰"
    )


# Запуск бота
async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в файле .env")

    bot = Bot(token=BOT_TOKEN)

    print("Expense Tracker Bot запущен!")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())