import aiosqlite
from datetime import datetime
import csv

DB_NAME = "expenses.db"

# Таблица: expenses (user_id, username, category, amount, date)

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS expenses ("
            "user_id INT, "
            "username TEXT, "
            "category TEXT, "
            "amount REAL, "
            "date TEXT)"
        )
        await db.commit()

async def add_expense(user_id: int, username: str, category: str, amount: float):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO expenses (user_id, username, category, amount, date) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, username, category, amount, datetime.now().isoformat())
        )
        await db.commit()

async def get_monthly_stats() -> str:
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            """
            SELECT category, SUM(amount) AS s
            FROM expenses
            WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
            GROUP BY category
            ORDER BY s DESC
            """
        )
        rows = await cur.fetchall()
        if not rows:
            return "За этот месяц пока нет расходов."
        total = sum(r[1] for r in rows)
        lines = [f"{cat}: {amt:.2f} руб" for cat, amt in rows]
        lines.append(f"ИТОГО: {total:.2f} руб")
        return "\n".join(lines)

async def export_data() -> str:
    path = "expenses_export.csv"
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT user_id, username, category, amount, date "
            "FROM expenses ORDER BY date DESC"
        )
        rows = await cur.fetchall()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "username", "category", "amount", "date"])
        w.writerows(rows)
    return path

# === Новое: очистка текущего месяца
async def reset_current_month():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            DELETE FROM expenses
            WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
            """
        )
        await db.commit()
