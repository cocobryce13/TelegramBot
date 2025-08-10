import logging
import os
from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv
from database import init_db, add_expense, get_monthly_stats, export_data, reset_current_month

# === ОБЯЗАТЕЛЬНО К ЗАПОМИНАНИЮ ===
# 1) Токен лежит в .env (BOT_TOKEN=...)
# 2) В ALLOWED_USERS — ЧИСЛОВЫЕ user_id участников общего бюджета
# 3) Статистика и reset — за ТЕКУЩИЙ месяц

load_dotenv()
API_TOKEN = os.getenv("BOT_TOKEN")

# Доступ участников (заполни своими ID)
ALLOWED_USERS = [559828944, 63218120]

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Категории расходов
CATEGORIES = [
    "🍔 Питание", "🚗 Авто", "🚌 Транспорт", "👶 Ребенок",
    "🎉 Развлечения", "👕 Вещи", "🧸 Безделушки",
    "💸 Обязательные платежи", "🏠 Быт", "🎓 Обучение"
]


# Клавиатура: категории + кнопка статистики
kb = ReplyKeyboardMarkup(resize_keyboard=True)
for c in CATEGORIES:
    kb.add(KeyboardButton(c))
kb.add(KeyboardButton("📊 Статистика"))

# Память выбора категории (user_id -> category)
user_state = {}

def is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USERS

@dp.message_handler(commands=["myid"])
async def cmd_myid(message: types.Message):
    await message.answer(f"Ваш Telegram ID: {message.from_user.id}")

@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message):
    if not is_allowed(message.from_user.id):
        await message.answer("Бот доступен только участникам общего бюджета.")
        return
    await message.answer("Выбери категорию:", reply_markup=kb)

@dp.message_handler(commands=["stats"])
async def cmd_stats(message: types.Message):
    if not is_allowed(message.from_user.id):
        return
    text = await get_monthly_stats()
    await message.answer(text)

@dp.message_handler(commands=["export"])
async def cmd_export(message: types.Message):
    if not is_allowed(message.from_user.id):
        return
    path = await export_data()
    try:
        await message.answer_document(open(path, "rb"))
    finally:
        if os.path.exists(path):
            os.remove(path)

@dp.message_handler(commands=["reset"])
async def cmd_reset(message: types.Message):
    if not is_allowed(message.from_user.id):
        return
    await reset_current_month()
    await message.answer("Текущий месяц обнулён ✅")

# Кнопка "📊 Статистика"
@dp.message_handler(lambda m: m.text == "📊 Статистика")
async def btn_stats(message: types.Message):
    if not is_allowed(message.from_user.id):
        return
    text = await get_monthly_stats()
    await message.answer(text)

# Выбор категории
@dp.message_handler(lambda m: m.text in CATEGORIES)
async def choose_category(message: types.Message):
    if not is_allowed(message.from_user.id):
        await message.answer("Бот доступен только участникам общего бюджета.")
        return
    user_state[message.from_user.id] = message.text
    await message.answer(f"Введи сумму для категории {message.text}:")

# Ввод суммы
@dp.message_handler(lambda m: m.from_user.id in user_state)
async def enter_amount(message: types.Message):
    if not is_allowed(message.from_user.id):
        return
    try:
        amount = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("Введите сумму числом, например: 350 или 200.50")
        return

    category = user_state.pop(message.from_user.id)
    username = message.from_user.username or ""
    await add_expense(message.from_user.id, username, category, amount)
    await message.answer(f"Записано: {amount:.2f} руб в {category}")

# Правильный запуск цикла (без asyncio.run)
if __name__ == "__main__":
    async def on_startup(dispatcher):
        await init_db()
    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)
