# -*- coding: utf-8 -*-
# Coffee order bot — только САМОВЫВОЗ (full menu, hardcoded token)

import os, json, logging, asyncio
from datetime import datetime, timedelta
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, FSInputFile
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("pickup_bot_full")

# ===== CONFIG (вшито) =====
BOT_TOKEN = "8122160813:AAE-bXmLRLc9rO9GK5WjhHz5XhoQ4udVBv4"   # твой токен
ADMIN_CHAT_ID = -4827357322                                    # чат бариста/группы

# ===== DATA / PRICES =====
ORDERS_FILE = "orders.json"
HISTORY_LIMIT = 10
RETENTION_DAYS = 90

LEMONADE_PRICES = {"s": 200, "m": 230, "l": 260}
BUBBLE_COFFEE_TEA = {"s": 350, "m": 450}  # 500/650 мл (s=500, m=650)
BUBBLE_ALT_MILK = {"s": 400, "m": 450}

MENU = {
    # КОФЕ
    "espresso":      {"title": "Эспрессо",           "prices": {"s": 100},                          "cat": "coffee"},
    "doppio":        {"title": "Доппио",             "prices": {"s": 130},                          "cat": "coffee"},
    "americano":     {"title": "Американо",          "prices": {"s": 140, "m": 170},                "cat": "coffee"},
    "cappuccino":    {"title": "Капучино",           "prices": {"s": 160, "m": 200},                "cat": "coffee"},
    "latte":         {"title": "Латте",              "prices": {"m": 200},                          "cat": "coffee"},
    "flatwhite":     {"title": "Флэт уайт",          "prices": {"m": 200},                          "cat": "coffee"},
    "raf":           {"title": "Раф",                "prices": {"m": 240},                          "cat": "coffee"},
    "mochaccino":    {"title": "Моккачино",          "prices": {"m": 240},                          "cat": "coffee"},
    "ice_latte":     {"title": "Айс латте",          "prices": {"s": 250, "m": 280, "l": 330},      "cat": "coffee"},
    "frappe":        {"title": "Фраппе",             "prices": {"s": 250, "m": 280, "l": 330},      "cat": "coffee"},
    "bounty":        {"title": "Баунти",             "prices": {"m": 280},                          "cat": "coffee"},
    "choco_pudding": {"title": "Шоколадный пудинг",  "prices": {"m": 280},                          "cat": "coffee"},
    "lav_raf":       {"title": "Лавандовый раф",     "prices": {"m": 280},                          "cat": "coffee"},
    # Новинка
    "ice_urbech":    {"title": "Айс кофе с урбечом", "prices": {"m": 300},                          "cat": "coffee"},

    # НЕ КОФЕ
    "matcha":        {"title": "Матча",              "prices": {"m": 190},                          "cat": "noncoffee"},
    "tea_bg":        {"title": "Чёрный/Зелёный чай", "prices": {"s": 70, "m": 90, "l": 120},        "cat": "noncoffee"},
    "house_tea":     {"title": "Фирменный чай",      "prices": {"m": 240},                          "cat": "noncoffee"},
    "cacao":         {"title": "Какао",              "prices": {"m": 180},                          "cat": "noncoffee"},
    "hot_choc":      {"title": "Горячий шоколад",    "prices": {"m": 220},                          "cat": "noncoffee"},
    "smoothie":      {"title": "Смузи",              "prices": {"m": 240},                          "cat": "noncoffee"},
    "fresh":         {"title": "Фреш",               "prices": {"m": 190},                          "cat": "noncoffee"},

    # ЛЕТНЕЕ МЕНЮ
    "latte_cinnabon":   {"title": "Латте Синнабон",                 "prices": {"m": 350}, "cat": "summer"},
    "ice_dubai":        {"title": "Айс Латте Дубайский Шоколад",   "prices": {"m": 350}, "cat": "summer"},
    "coffee_tonic":     {"title": "Кофе Тоник",                     "prices": {"m": 300}, "cat": "summer"},
    "coffee_cola":      {"title": "Кофе Кола",                      "prices": {"m": 300}, "cat": "summer"},
    "ice_latte_balls":  {"title": "Айс-Латте с Джус БОЛЛАМИ",       "prices": {"m": 350}, "cat": "summer"},
    "cacao_straw":      {"title": "Какао Клубника в Шоколаде",     "prices": {"m": 300}, "cat": "summer"},
    "matcha_tonic":     {"title": "Матча Тоник с Джемом",           "prices": {"m": 300}, "cat": "summer"},
    "matcha_balls":     {"title": "Матча с Джус БОЛЛАМИ",           "prices": {"m": 350}, "cat": "summer"},
    "bubble_tea":       {"title": "Бабл Ти",                        "prices": {"m": 350}, "cat": "summer"},

    # АВТОРСКОЕ
    "bumble_orange": {"title": "Бамбл апельсиновый", "prices": {"m": 260}, "cat": "signature"},
    "bumble_grape":  {"title": "Бамбл грейпфрут",    "prices": {"m": 260}, "cat": "signature"},
    "bumble_matcha": {"title": "Бамбл матча",        "prices": {"m": 260}, "cat": "signature"},
    "cheese_raf":    {"title": "Сырный раф",         "prices": {"m": 270}, "cat": "signature"},
    "nut_raf":       {"title": "Ореховый раф",       "prices": {"m": 270}, "cat": "signature"},
    "snickers":      {"title": "Сникерс",            "prices": {"m": 290}, "cat": "signature"},

    # ЛИМОНАДЫ + ШЕЙКИ
    "lem_kiwi_feijoa":   {"title": "Лимонад Киви фейхоа",     "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_lemon_basil":   {"title": "Лимонад Лимон базилик",   "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_mango_passion": {"title": "Лимонад Манго маракуйя",  "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_berry":         {"title": "Лимонад Ягодный",         "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_citrus":        {"title": "Лимонад Цитрусовый",      "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_rasp_mint":     {"title": "Лимонад Малина мята",     "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_mojito_straw":  {"title": "Мохито клубника",         "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "lem_mojito_lime":   {"title": "Мохито лайм",             "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_straw":       {"title": "Молочный коктейль Клубника", "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_vanilla":     {"title": "Молочный коктейль Ваниль",   "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_choco":       {"title": "Молочный коктейль Шоколад",  "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_raspberry":   {"title": "Молочный коктейль Малина",   "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_banana":      {"title": "Молочный коктейль Банан",    "prices": LEMONADE_PRICES, "cat": "lemonade"},
    "shake_cherry":      {"title": "Молочный коктейль Вишня",    "prices": LEMONADE_PRICES, "cat": "lemonade"},

    # 🧋 BUBBLE TEA (500/650 мл)
    "bt_cof_straw_whitech": {"title": "Bubble Латте клубника белый шоколад", "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_cof_blue_lav":      {"title": "Bubble Латте черника лаванда",        "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_cof_straw_lychee":  {"title": "Bubble Латте клубника личи",          "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_cof_blue_blackb":   {"title": "Bubble Латте черника ежевика",        "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_cof_mango_lychee":  {"title": "Bubble Латте манго личи",             "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_cof_straw_banana":  {"title": "Bubble Латте клубника банан",         "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_tea_berry":         {"title": "Bubble Чай ягодный",                   "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_tea_mango_blue":    {"title": "Bubble Чай манго черника",             "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_tea_kiwi_straw":    {"title": "Bubble Чай киви клубника",             "prices": BUBBLE_COFFEE_TEA, "cat": "bubble"},
    "bt_alt_caramel_ban_straw": {"title": "Bubble Альт. молоко: карамельный банан и клубника", "prices": BUBBLE_ALT_MILK, "cat": "bubble"},
    "bt_alt_pistach_rasp_straw": {"title": "Bubble Альт. молоко: фисташка-малина и клубника",  "prices": BUBBLE_ALT_MILK, "cat": "bubble"},
}

# Молоко и допы (на чашку)
MILK = {"reg": ("Обычное", 0), "oat": ("Овсяное", 60), "alm": ("Миндальное", 60)}
EXTRAS = {"topping": ("Топпинг", 30), "marsh": ("Маршмэллоу", 30), "lemon": ("Лимон", 10), "mint": ("Мята", 10), "volume": ("Объём", 30)}

# Где молоко НЕ спрашиваем
NO_MILK_CATS = {"lemonade", "bubble"}
NO_MILK_ITEMS = {"tea_bg", "house_tea", "smoothie", "fresh"}

PROMO_IMAGE = "3133A50E-5284-47C1-A999-198756B21A09.jpeg"  # опционально

# ===== HISTORY =====
HISTORY = {}

def load_history():
    global HISTORY
    try:
        if os.path.exists(ORDERS_FILE):
            with open(ORDERS_FILE, "r", encoding="utf-8") as f:
                HISTORY = json.load(f)
        else:
            HISTORY = {}
    except Exception:
        HISTORY = {}

def save_history():
    try:
        with open(ORDERS_FILE, "w", encoding="utf-8") as f:
            json.dump(HISTORY, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def _parse(ts: str) -> Optional[datetime]:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(ts, fmt)
        except:
            pass
    return None

def cleanup_old():
    cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
    changed = False
    for uid, arr in list(HISTORY.items()):
        keep = []
        for e in arr:
            dt = _parse(e.get("ts", ""))
            if not dt or dt >= cutoff:
                keep.append(e)
        if len(keep) != len(arr):
            HISTORY[uid] = keep[:HISTORY_LIMIT]
            changed = True
    if changed:
        save_history()

def push_history(user_id: int, data: dict):
    uid = str(user_id)
    arr = HISTORY.setdefault(uid, [])
    e = data.copy()
    e["ts"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    arr.insert(0, e)
    del arr[HISTORY_LIMIT:]
    save_history()

async def cleanup_job():
    while True:
        cleanup_old()
        await asyncio.sleep(24*60*60)

# ===== FSM =====
class Flow(StatesGroup):
    picking_category = State()
    picking_item = State()
    picking_size = State()
    picking_milk = State()
    picking_extras = State()
    picking_qty = State()
    contact = State()
    confirm = State()

router = Router()

# ===== UI =====
def rows(btns, n=2):
    return [btns[i:i+n] for i in range(0, len(btns), n)]

def kb_home(text="← В меню"):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, callback_data="menu:home")]])

def format_prices(item_key: str) -> str:
    p = MENU[item_key]["prices"]
    parts = []
    for k in ("s", "m", "l"):
        if k in p:
            if MENU[item_key]["cat"] == "bubble":
                lab = "500 мл" if k == "s" else "650 мл" if k == "m" else k.upper()
            else:
                lab = k.upper()
            parts.append(f"{lab} {p[k]}₽")
    if not parts:
        return f"{list(p.values())[0]}₽"
    return " / ".join(parts)

def kb_categories():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="☕ Кофе", callback_data="cat:coffee")],
        [InlineKeyboardButton(text="🍵 Не кофе", callback_data="cat:noncoffee")],
        [InlineKeyboardButton(text="🌞 Летнее меню", callback_data="cat:summer")],
        [InlineKeyboardButton(text="✨ Авторское", callback_data="cat:signature")],
        [InlineKeyboardButton(text="🥤 Лимонады", callback_data="cat:lemonade")],
        [InlineKeyboardButton(text="🧋 Bubble Tea", callback_data="cat:bubble")],
        [InlineKeyboardButton(text="🕘 История заказов", callback_data="history:open")],
    ])

def kb_menu_for(category: str):
    items = [(k, v["title"], format_prices(k)) for k, v in MENU.items() if v["cat"] == category]
    items.sort(key=lambda x: x[1].lower())
    btns = [InlineKeyboardButton(text=f"{t} — {pr}", callback_data=f"item:{k}") for k, t, pr in items]
    grid = rows(btns, 2)
    grid.append([InlineKeyboardButton(text="← В меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=grid)

def kb_sizes(item_key: str):
    prices = MENU[item_key]["prices"]
    btns = []
    for k, v in prices.items():
        lab = "500 мл" if (MENU[item_key]["cat"] == "bubble" and k == "s") else ("650 мл" if (MENU[item_key]["cat"] == "bubble" and k == "m") else k.upper())
        btns.append(InlineKeyboardButton(text=f"{lab} — {v}₽", callback_data=f"size:{k}"))
    grid = rows(btns, 3)
    grid.append([InlineKeyboardButton(text="← В меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=grid)

def kb_milk():
    btns = [InlineKeyboardButton(text=(f"{lbl} (+{extra}₽)" if extra else lbl), callback_data=f"milk:{k}") for k, (lbl, extra) in MILK.items()]
    grid = rows(btns, 2)
    grid.append([InlineKeyboardButton(text="← В меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=grid)

def kb_extras(selected: set):
    btns = [InlineKeyboardButton(text=f"{'✅' if k in selected else '◻️'} {title} (+{price}₽)", callback_data=f"extra:{k}") for k, (title, price) in EXTRAS.items()]
    grid = rows(btns, 2)
    grid.append([InlineKeyboardButton(text="Далее ➜", callback_data="extra:next")])
    grid.append([InlineKeyboardButton(text="← В меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=grid)

def kb_qty():
    btns = [InlineKeyboardButton(text=str(i), callback_data=f"qty:{i}") for i in [1, 2, 3, 4]]
    return InlineKeyboardMarkup(inline_keyboard=[btns, [InlineKeyboardButton(text="← В меню", callback_data="menu:home")]])

def kb_confirm():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm:yes")],
        [InlineKeyboardButton(text="🔄 Изменить", callback_data="confirm:no")],
        [InlineKeyboardButton(text="← В меню", callback_data="menu:home")],
    ])

# ===== PRICE =====
def base_price(item: str, size: str) -> int:
    return MENU[item]["prices"][size]

def item_requires_milk(item: str) -> bool:
    return MENU[item]["cat"] not in NO_MILK_CATS and item not in NO_MILK_ITEMS

def extras_per_cup(milk: Optional[str], extras: set, item: str) -> int:
    add = 0
    if milk and item_requires_milk(item):
        add += MILK[milk][1]
    for k in extras:
        add += EXTRAS[k][1]
    return add

def calc_total(item: str, size: str, qty: int, milk: Optional[str], extras: set) -> int:
    return base_price(item, size) * qty + extras_per_cup(milk, extras, item) * qty

def _size_label(item_key: str, size_key: str) -> str:
    if MENU[item_key]["cat"] == "bubble":
        return "500 мл" if size_key == "s" else ("650 мл" if size_key == "m" else size_key.upper())
    return size_key.upper()

def _fmt_extras(extras: set) -> str:
    return "—" if not extras else ", ".join(EXTRAS[k][0] for k in extras)

# ===== HANDLERS =====
@router.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    try:
        if os.path.exists(PROMO_IMAGE):
            await m.answer_photo(
                photo=FSInputFile(PROMO_IMAGE),
                caption="🔥 Новинка недели: <b>Айс кофе с урбечом</b>\nПопробуйте сейчас!",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔥 Попробовать новинку", callback_data="item:ice_urbech")]])
            )
    except Exception:
        pass
    await m.answer("Выберите категорию:", reply_markup=kb_categories())
    await state.set_state(Flow.picking_category)

@router.message(Command("id"))
async def cmd_id(m: Message):
    await m.answer(f"chat_id: <code>{m.chat.id}</code>", parse_mode=ParseMode.HTML)

@router.callback_query(F.data == "menu:home")
async def go_home(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await c.message.answer("Выберите категорию:", reply_markup=kb_categories())
    await state.set_state(Flow.picking_category)

@router.callback_query(F.data.startswith("cat:"))
async def pick_category(c: CallbackQuery, state: FSMContext):
    cat = c.data.split(":")[1]
    await c.answer("Категория выбрана ✅")
    await c.message.answer("Выберите напиток:", reply_markup=kb_menu_for(cat))
    await state.set_state(Flow.picking_item)

@router.callback_query(F.data.startswith("item:"))
async def pick_item(c: CallbackQuery, state: FSMContext):
    item = c.data.split(":")[1]
    await state.update_data(item=item, extras=set())
    prices = MENU[item]["prices"]
    await c.answer("Напиток выбран ✅")
    if len(prices) == 1:
        size = next(iter(prices.keys()))
        await state.update_data(size=size)
        if item_requires_milk(item):
            await c.message.answer("Выберите молоко:", reply_markup=kb_milk())
            await state.set_state(Flow.picking_milk)
        else:
            await c.message.answer("Дополнительно (можно несколько):", reply_markup=kb_extras(set()))
            await state.set_state(Flow.picking_extras)
    else:
        await c.message.answer("Выберите размер:", reply_markup=kb_sizes(item))
        await state.set_state(Flow.picking_size)

@router.callback_query(F.data.startswith("size:"))
async def pick_size(c: CallbackQuery, state: FSMContext):
    size = c.data.split(":")[1]
    data = await state.get_data()
    item = data["item"]
    await state.update_data(size=size)
    await c.answer("Размер выбран ✅")
    if item_requires_milk(item):
        await c.message.answer("Выберите молоко:", reply_markup=kb_milk())
        await state.set_state(Flow.picking_milk)
    else:
        await c.message.answer("Дополнительно (можно несколько):", reply_markup=kb_extras(set()))
        await state.set_state(Flow.picking_extras)

@router.callback_query(F.data.startswith("milk:"))
async def pick_milk(c: CallbackQuery, state: FSMContext):
    milk = c.data.split(":")[1]
    await state.update_data(milk=milk)
    await c.answer("Молоко выбрано ✅")
    await c.message.answer("Дополнительно (можно несколько):", reply_markup=kb_extras(set()))
    await state.set_state(Flow.picking_extras)

@router.callback_query(F.data.startswith("extra:"))
async def extras_toggle_or_next(c: CallbackQuery, state: FSMContext):
    action = c.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("extras", set()))
    if action == "next":
        await c.answer("Далее")
        await c.message.answer("Сколько чашек?", reply_markup=kb_qty())
        await state.set_state(Flow.picking_qty)
        return
    if action in selected:
        selected.remove(action)
    else:
        selected.add(action)
    await state.update_data(extras=selected)
    await c.answer("Ок")
    await c.message.edit_reply_markup(reply_markup=kb_extras(selected))

@router.callback_query(F.data.startswith("qty:"))
async def pick_qty(c: CallbackQuery, state: FSMContext):
    qty = int(c.data.split(":")[1])
    await state.update_data(qty=qty)
    await c.answer("Количество принято ☑️")
    await c.message.answer("Ваше имя и телефон (например: Иван, +7 900 000-00-00):", reply_markup=kb_home())
    await state.set_state(Flow.contact)

@router.message(Flow.contact)
async def get_contact(m: Message, state: FSMContext):
    contact = (m.text or "").strip()
    if not contact or sum(ch.isdigit() for ch in contact) < 6:
        await m.answer("Пожалуйста, укажите имя и телефон.", reply_markup=kb_home())
        return
    await state.update_data(contact=contact)
    data = await state.get_data()
    item_key = data["item"]; size = data["size"]; qty = data["qty"]
    milk_key = data.get("milk") if item_requires_milk(item_key) else None
    extras = set(data.get("extras", set()))
    total = calc_total(item_key, size, qty, milk_key, extras)
    text = (
        f"<b>Заказ:</b> {MENU[item_key]['title']} {_size_label(item_key, size)}\n"
        f"Молоко: {(MILK[milk_key][0] if milk_key else '—')}\n"
        f"Дополнительно: {_fmt_extras(extras)}\n"
        f"Кол-во: {qty}\n"
        f"Контакты: {contact}\n"
        f"Получение: Самовывоз\n"
        f"<b>Итого: {total} ₽</b>"
    )
    await m.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb_confirm())
    await state.set_state(Flow.confirm)

@router.callback_query(F.data == "confirm:yes")
async def confirm_yes(c: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    item_key = data["item"]; size = data["size"]; qty = data["qty"]
    milk_key = data.get("milk") if item_requires_milk(item_key) else None
    extras = set(data.get("extras", set()))
    total = calc_total(item_key, size, qty, milk_key, extras)
    summary = (
        f"✅ Новый заказ (самовывоз)\n"
        f"{MENU[item_key]['title']} {_size_label(item_key, size)} ×{qty}\n"
        f"Молоко: {(MILK[milk_key][0] if milk_key else '—')}\n"
        f"Дополнительно: {_fmt_extras(extras)}\n"
        f"Клиент: {data['contact']}\n"
        f"Итого: {total} ₽"
    )
    await c.answer("Принято ✅")
    await c.message.answer("Спасибо! Заказ принят. 👌", reply_markup=kb_home("Вернуться в меню"))
    try:
        await c.bot.send_message(chat_id=ADMIN_CHAT_ID, text=summary)
    except Exception:
        log.exception("send to ADMIN_CHAT_ID failed")
    push_history(c.from_user.id, data)
    await state.clear()

@router.callback_query(F.data == "confirm:no")
async def confirm_no(c: CallbackQuery, state: FSMContext):
    await c.answer("Отменено")
    await state.clear()
    await c.message.answer("Заказ отменён.", reply_markup=kb_home("Вернуться в меню"))

# История
def kb_history(user_id: int):
    arr = HISTORY.get(str(user_id), [])
    if not arr:
        return None
    btns = []
    for i, d in enumerate(arr[:5]):
        title = MENU.get(d["item"], {}).get("title", d["item"])
        size_label = _size_label(d["item"], d.get("size", "m"))
        ts = d.get("ts", "")
        btns.append([InlineKeyboardButton(text=f"{i+1}) {title} • {size_label} • {ts}", callback_data=f"reorder:{i}")])
    btns.append([InlineKeyboardButton(text="← В меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=btns)

@router.callback_query(F.data == "history:open")
async def history_open(c: CallbackQuery, state: FSMContext):
    kb = kb_history(c.from_user.id)
    await c.answer()
    if not kb:
        await c.message.answer("История заказов пуста.", reply_markup=kb_categories())
        await state.set_state(Flow.picking_category)
    else:
        await c.message.answer("Последние заказы — нажмите, чтобы повторить:", reply_markup=kb)

@router.callback_query(F.data.startswith("reorder:"))
async def reorder(c: CallbackQuery, state: FSMContext):
    idx = int(c.data.split(":")[1])
    arr = HISTORY.get(str(c.from_user.id), [])
    await c.answer()
    if idx >= len(arr):
        await c.message.answer("Запись не найдена.", reply_markup=kb_categories())
        await state.set_state(Flow.picking_category)
        return
    d = arr[idx]
    await state.update_data(**d)
    total = calc_total(d["item"], d["size"], d["qty"], (d.get("milk") if item_requires_milk(d["item"]) else None), set(d.get("extras", [])))
    text = (
        f"<b>Повтор заказа:</b> {MENU[d['item']]['title']} {_size_label(d['item'], d['size'])} ×{d['qty']}\n"
        f"Молоко: {(MILK.get(d.get('milk', 'reg'), ('—', 0))[0] if item_requires_milk(d['item']) else '—')}\n"
        f"Дополнительно: {_fmt_extras(set(d.get('extras', [])))}\n"
        f"Контакты: {d.get('contact', '—')}\n"
        f"Получение: Самовывоз\n"
        f"<b>Итого: {total} ₽</b>"
    )
    await c.message.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb_confirm())
    await state.set_state(Flow.confirm)

# Fallback
@router.callback_query()
async def fallback(c: CallbackQuery):
    await c.answer("Возвращаю в меню", show_alert=False)
    await c.message.answer("Выберите категорию:", reply_markup=kb_categories())

# ===== RUN =====
async def main():
    load_history()
    cleanup_old()
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    asyncio.create_task(cleanup_job())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())