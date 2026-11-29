import sqlite3
from pathlib import Path


# Путь к файлу базы данных
DB_PATH = Path(__file__).resolve().parent / "expenses.db"


# Создание таблицы расходов
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

    print("Database initialized!")


# Добавление расхода
def add_expense(user_id, amount, category, description=""):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses
            (user_id, amount, category, description)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, amount, category, description)
        )

        return cursor.lastrowid


# Получение расходов пользователя
def get_expenses(user_id, limit=10):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            SELECT id, amount, category, description, created_at
            FROM expenses
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit)
        )

        return cursor.fetchall()

# Получение общей статистики расходов
def get_expense_stats(user_id):
    with sqlite3.connect(DB_PATH) as conn:

        # Количество операций и общая сумма
        cursor = conn.execute(
            """
            SELECT COUNT(*), COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE user_id = ?
            """,
            (user_id,)
        )

        count, total = cursor.fetchone()

        # Суммы расходов по категориям
        cursor = conn.execute(
            """
            SELECT category, SUM(amount)
            FROM expenses
            WHERE user_id = ?
            GROUP BY category
            ORDER BY SUM(amount) DESC
            """,
            (user_id,)
        )

        categories = cursor.fetchall()

    return count, total, categories


# Получение самой затратной категории
def get_top_category(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            SELECT category, SUM(amount)
            FROM expenses
            WHERE user_id = ?
            GROUP BY category
            ORDER BY SUM(amount) DESC
            LIMIT 1
            """,
            (user_id,)
        )

        return cursor.fetchone()