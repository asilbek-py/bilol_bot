from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo, InlineKeyboardButton
import logging
import json
import asyncio

API_TOKEN = "8588570634:AAGhLYm4N_oQIwFnIYI0YG2IS2_6AcFbbP8"  # Token bosing

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

WEB_APP_URL = "https://petgamebot.netlify.app/"

# In-memory user storage (misol uchun)
USERS = {}

# Foydalanuvchi statistikasi
def get_user_stats(user_id):
    user = USERS.get(user_id, {"nick": "Guest", "coins": 150, "rep": 0, "awards": 0, "marriages": 0})
    return user

# /start komandasi
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if user_id not in USERS:
        USERS[user_id] = {"nick": message.from_user.first_name, "coins": 150, "rep": 0, "awards": 0, "marriages": 0}

    # Main keyboard with Web App button
    kb = types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="🐾 PetGame", web_app=WebAppInfo(url=WEB_APP_URL))],
            [types.KeyboardButton(text="📊 Статистика"), types.KeyboardButton(text="🛒 Магазин")],
        ],
        resize_keyboard=True
    )
    inline_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🐾 PetGame", web_app=WebAppInfo(url=WEB_APP_URL))]
    ])
    await message.answer(f"Привет, {message.from_user.full_name}! 👋\nДобро пожаловать в PetGame 🐱", reply_markup=kb)
    await message.answer("Или нажми на кнопку ниже, чтобы открыть Web App:", reply_markup=inline_kb)
    logging.info(f"[START] {message.from_user.full_name} ({user_id}) вошел в бота")

# Inline shop keyboard
def get_shop_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton(text="💰 Купить 50 монет", callback_data="buy_coins_50"),
        InlineKeyboardButton(text="⭐ Обменять 20💰 → 5⭐", callback_data="exchange_20_5")
    )
    kb.add(
        InlineKeyboardButton(text="🔄 Размут (50💰)", callback_data="buy_unmute"),
        InlineKeyboardButton(text="🔓 Разбан (200💰)", callback_data="buy_unban")
    )
    return kb

# Inline admin keyboard
def get_admin_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(text="➕ Добавить предмет", callback_data="admin_add_item"))
    kb.add(InlineKeyboardButton(text="🗑 Сбросить пользователя", callback_data="admin_reset_user"))
    return kb

# Обработка callback query
@dp.callback_query(F.data)
async def callbacks(query: types.CallbackQuery):
    user_id = query.from_user.id
    user = get_user_stats(user_id)

    if query.data == "buy_coins_50":
        user["coins"] += 50
        await query.answer("💰 Куплено 50 монет!")
        logging.info(f"[SHOP] {user_id} купил 50 монет")
    elif query.data == "exchange_20_5":
        if user["coins"] >= 20:
            user["coins"] -= 20
            user["rep"] += 5
            await query.answer("⭐ 20💰 → 5⭐ успешно обменяно")
            logging.info(f"[EXCHANGE] {user_id} 20💰 → 5⭐")
        else:
            await query.answer("Недостаточно монет!", show_alert=True)
    elif query.data == "buy_unmute":
        if user["coins"] >= 50:
            user["coins"] -= 50
            await query.answer("🔄 Размут куплен")
            logging.info(f"[SHOP] {user_id} купил Размут")
        else:
            await query.answer("Недостаточно монет!", show_alert=True)
    elif query.data == "buy_unban":
        if user["coins"] >= 200:
            user["coins"] -= 200
            await query.answer("🔓 Разбан куплен")
            logging.info(f"[SHOP] {user_id} купил Разбан")
        else:
            await query.answer("Недостаточно монет!", show_alert=True)
    elif query.data == "admin_add_item":
        await query.message.answer("Введите название и стоимость через пробел, пример: Монета 100")
    elif query.data == "admin_reset_user":
        if user_id in USERS:
            USERS.pop(user_id)
            await query.message.answer("Пользователь сброшен 🗑")
            logging.info(f"[ADMIN] {user_id} сброшен")
    await query.message.edit_reply_markup(get_shop_keyboard())

# Обработка текста для админ команды
@dp.message(F.text.regexp(r"^\w+ \d+$"))
async def admin_add_item(message: types.Message):
    text = message.text.strip().split()
    name = " ".join(text[:-1])
    cost = int(text[-1])
    await message.answer(f"Добавлен предмет: {name} ({cost}💰)")
    logging.info(f"[ADMIN] Добавлен предмет {name} за {cost}💰")

# Обработка Web App data
@dp.message(F.web_app_data)
async def web_app_handler(message: types.Message):
    user_id = message.from_user.id
    data = message.web_app_data.data  # JSON string
    try:
        obj = json.loads(data)
        USERS[user_id].update(obj)
        await message.answer(f"✅ Данные синхронизированы с Web App: {obj}")
        logging.info(f"[WEBAPP] {user_id} data synced: {obj}")
    except Exception as e:
        await message.answer("❌ Ошибка обработки данных Web App")
        logging.error(f"[WEBAPP ERROR] {e}")

# Статистика пользователя
@dp.message(F.text=="📊 Статистика")
async def show_stats(message: types.Message):
    user = get_user_stats(message.from_user.id)
    text = (
        f"📊 Статистика {user['nick']}:\n"
        f"💰 Монеты: {user['coins']}\n"
        f"⭐ Репутация: {user['rep']}\n"
        f"🏆 Награды: {user['awards']}\n"
        f"💍 Браки: {user['marriages']}"
    )
    await message.answer(text)

# Магазин кнопка
@dp.message(F.text=="🛒 Магазин")
async def show_shop(message: types.Message):
    await message.answer("🛒 Магазин:", reply_markup=get_shop_keyboard())

# Запуск
async def main():
    logging.info("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
