import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv
from datetime import date, timedelta

from database import (
    init_db,
    add_expense,
    get_expenses,
    get_expense_stats,
    get_top_category,
    delete_last_expense,
    get_period_stats
)

# Загружаем настройки
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")


# Создаем диспетчер с хранилищем состояний
dp = Dispatcher(storage=MemoryStorage())


# Состояния добавления расхода
class ExpenseForm(StatesGroup):
    waiting_amount = State()
    waiting_category = State()
    waiting_description = State()


# Главное меню
main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="➕ Добавить расход"),
            KeyboardButton(text="📋 Мои расходы")
        ]
    ],
    resize_keyboard=True
)


# Клавиатура категорий
category_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🍔 Еда"),
            KeyboardButton(text="🚗 Транспорт")
        ],
        [
            KeyboardButton(text="🎮 Развлечения"),
            KeyboardButton(text="🛍 Покупки")
        ],
        [
            KeyboardButton(text="🏠 Другое")
        ]
    ],
    resize_keyboard=True
)


# Команда /start
@dp.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Привет! 👋\n\n"
        "Я Expense Tracker Bot.\n"
        "Помогу тебе учитывать расходы!\n\n"
        "Выбери действие:",
        reply_markup=main_keyboard
    )


# Отмена операции
@dp.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Операция отменена.",
        reply_markup=main_keyboard
    )

# Просмотр статистики расходов
@dp.message(Command("stats"))
async def show_stats(message: Message):
    user_id = message.from_user.id

    count, total, categories = get_expense_stats(user_id)

    if count == 0:
        await message.answer(
            "📊 У тебя пока нет расходов.\n"
            "Сначала добавь свою первую операцию!"
        )
        return

    response = (
        "📊 Твоя статистика расходов\n\n"
        f"💰 Всего потрачено: {total:.2f}\n"
        f"🧾 Количество операций: {count}\n\n"
        "📁 Расходы по категориям:\n"
    )

    for category, amount in categories:
        response += f"\n{category}: {amount:.2f}"

    top_category = get_top_category(user_id)

    if top_category:
        response += (
            "\n\n🏆 Самая затратная категория:\n"
            f"{top_category[0]} — {top_category[1]:.2f}"
        )

    await message.answer(response)

# Удаление последнего расхода
@dp.message(Command("delete"))
async def delete_expense_handler(message: Message):
    user_id = message.from_user.id

    expense = delete_last_expense(user_id)

    if expense is None:
        await message.answer(
            "У тебя пока нет расходов для удаления."
        )
        return

    expense_id, amount, category = expense

    await message.answer(
        "✅ Последний расход удалён!\n\n"
        f"💰 Сумма: {amount:.2f}\n"
        f"📁 Категория: {category}"
    )

# Расходы за сегодня
@dp.message(Command("today"))
async def today_stats(message: Message):
    user_id = message.from_user.id

    count, total = get_period_stats(
        user_id,
        date.today().isoformat()
    )

    await message.answer(
        "📅 Расходы за сегодня\n\n"
        f"Операций: {count}\n"
        f"Потрачено: {total:.2f}"
    )


# Расходы за текущий месяц
@dp.message(Command("month"))
async def month_stats(message: Message):
    user_id = message.from_user.id

    first_day = date.today().replace(day=1).isoformat()

    count, total = get_period_stats(user_id, first_day)

    await message.answer(
        "📊 Расходы за месяц\n\n"
        f"Операций: {count}\n"
        f"Потрачено: {total:.2f}"
    )

# Начало добавления расхода
@dp.message(F.text == "➕ Добавить расход")
async def add_expense_start(message: Message, state: FSMContext):
    await state.set_state(ExpenseForm.waiting_amount)

    await message.answer(
        "Введи сумму расхода.\n"
        "Например: 250 или 150.50"
    )


# Получение суммы
@dp.message(ExpenseForm.waiting_amount)
async def process_amount(message: Message, state: FSMContext):
    try:
        amount = float(message.text.replace(",", "."))

        if amount <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(
            "Неверная сумма. Введи положительное число, например 250."
        )
        return

    await state.update_data(amount=amount)
    await state.set_state(ExpenseForm.waiting_category)

    await message.answer(
        "Выбери категорию расхода:",
        reply_markup=category_keyboard
    )


# Получение категории
@dp.message(ExpenseForm.waiting_category)
async def process_category(message: Message, state: FSMContext):
    categories = [
        "🍔 Еда",
        "🚗 Транспорт",
        "🎮 Развлечения",
        "🛍 Покупки",
        "🏠 Другое"
    ]

    if message.text not in categories:
        await message.answer("Пожалуйста, выбери категорию кнопкой.")
        return

    await state.update_data(category=message.text)
    await state.set_state(ExpenseForm.waiting_description)

    await message.answer(
        "Добавь комментарий к расходу.\n"
        "Например: Обед в кафе.\n\n"
        "Если комментарий не нужен, напиши «Пропустить»."
    )


# Получение комментария и сохранение расхода
@dp.message(ExpenseForm.waiting_description)
async def process_description(message: Message, state: FSMContext):
    description = message.text.strip()

    if not description:
        await message.answer("Введи комментарий или напиши «Пропустить».")
        return

    if description.lower() == "пропустить":
        description = ""

    data = await state.get_data()

    user_id = message.from_user.id
    expense_id = add_expense(
        user_id=user_id,
        amount=data["amount"],
        category=data["category"],
        description=description
    )

    await state.clear()

    await message.answer(
        f"✅ Расход успешно сохранён!\n\n"
        f"Сумма: {data['amount']:.2f}\n"
        f"Категория: {data['category']}\n"
        f"Комментарий: {description or 'Нет'}\n"
        f"Номер операции: {expense_id}",
        reply_markup=main_keyboard
    )


# Просмотр последних расходов
@dp.message(F.text == "📋 Мои расходы")
async def show_expenses(message: Message):
    expenses = get_expenses(message.from_user.id, limit=10)

    if not expenses:
        await message.answer(
            "У тебя пока нет расходов.",
            reply_markup=main_keyboard
        )
        return

    response = "📋 Твои последние расходы:\n\n"

    for expense in expenses:
        expense_id, amount, category, description, created_at = expense

        response += (
            f"#{expense_id}\n"
            f"💰 Сумма: {amount:.2f}\n"
            f"📁 Категория: {category}\n"
            f"📝 Комментарий: {description or 'Нет'}\n"
            f"📅 Дата: {created_at}\n\n"
        )

    await message.answer(
        response,
        reply_markup=main_keyboard
    )


# Запуск бота
async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в файле .env")

    init_db()

    bot = Bot(token=BOT_TOKEN)

    print("Expense Tracker Bot запущен!")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())