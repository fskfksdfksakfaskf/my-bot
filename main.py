import asyncio
import logging
import aiohttp
import uuid
import time
import random
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токены
TELEGRAM_TOKEN = '8505750799:AAEvvNBlUJyC7VP6-Z3CFh3O0R0DA_PGM6E'
CRYPTOBOT_TOKEN = '338353:AAb9d9F5IyWm5whYzJ3poUq7cGQVkMup1xS'

# Инициализация бота и диспетчера
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# ID администратора (замените на ваш ID)
ADMIN_IDS = [1847353866]  # Замените на ваш Telegram ID

# База ключей
LICENSE_KEYS = [
    "RELAX-DAY-7A3B9C", "RELAX-DAY-8D4E2F", "RELAX-DAY-1F6A5C", "RELAX-DAY-9B3C7D", "RELAX-DAY-2E8F1A",
    "RELAX-DAY-5C9D2E", "RELAX-DAY-3A7B8F", "RELAX-DAY-6D2E9A", "RELAX-DAY-4F1B6C", "RELAX-DAY-8A5D3E",
    "RELAX-DAY-7E9F2B", "RELAX-DAY-1C4D8A", "RELAX-DAY-9E3B7F", "RELAX-DAY-2B6D4A", "RELAX-DAY-5F8C1E",
    
    "RELAX-WEEK-3A9B7C", "RELAX-WEEK-8D2F5E", "RELAX-WEEK-1E6C9A", "RELAX-WEEK-7B4D8F", "RELAX-WEEK-2A5E1C",
    "RELAX-WEEK-9F3B6D", "RELAX-WEEK-4C8E2A", "RELAX-WEEK-6D1F9B", "RELAX-WEEK-3E7A5C", "RELAX-WEEK-8B2D6F",
    "RELAX-WEEK-1A9E4D", "RELAX-WEEK-5F7C3B", "RELAX-WEEK-2D8B1E", "RELAX-WEEK-9C4A7F", "RELAX-WEEK-6E3D5A",
    
    "RELAX-MONTH-7B1D9F", "RELAX-MONTH-3E8A5C", "RELAX-MONTH-9F2B6D", "RELAX-MONTH-4C7E1A", "RELAX-MONTH-8D3F9B",
    "RELAX-MONTH-2A6C4E", "RELAX-MONTH-5F1B8D", "RELAX-MONTH-1E9A3C", "RELAX-MONTH-7D4F2B", "RELAX-MONTH-3B8E6A",
    "RELAX-MONTH-9A1D7F", "RELAX-MONTH-6C2E5B", "RELAX-MONTH-4F9B3D", "RELAX-MONTH-8E5A1C", "RELAX-MONTH-2D7F4B",
    
    "RELAX-LIFETIME-5A9E3F", "RELAX-LIFETIME-8C1D7B", "RELAX-LIFETIME-3F6B2A", "RELAX-LIFETIME-9E4C8D", "RELAX-LIFETIME-2B7F5C",
    "RELAX-LIFETIME-6D3A9E", "RELAX-LIFETIME-1F8B4D", "RELAX-LIFETIME-7C2E6A", "RELAX-LIFETIME-4A9D1F", "RELAX-LIFETIME-8F5B3C",
    "RELAX-LIFETIME-3D7A2E", "RELAX-LIFETIME-9B1F6C", "RELAX-LIFETIME-5E8D4A", "RELAX-LIFETIME-2C9B7F", "RELAX-LIFETIME-6A3E8D"
]

# Хранилище данных
users_data = {}
pending_payments = {}
used_keys = {}  # {key: {user_id, product, period, used_at, expires_at}}
available_keys = {
    'day': [key for key in LICENSE_KEYS if 'DAY' in key],
    'week': [key for key in LICENSE_KEYS if 'WEEK' in key],
    'month': [key for key in LICENSE_KEYS if 'MONTH' in key],
    'forever': [key for key in LICENSE_KEYS if 'LIFETIME' in key]
}

# Цены продуктов
PRICES = {
    "pro": {
        "day": 1.5,
        "week": 3.5,
        "month": 5.0,
        "forever": 10.0
    },
    "premium": {
        "day": 2.0,
        "week": 5.0,
        "month": 10.0,
        "forever": 15.0
    }
}

# Тексты продуктов
PRODUCT_INFO = {
    "pro": {
        "name": "Relax Pro 2.0",
        "description": "🚀 Professional PC optimization tool"
    },
    "premium": {
        "name": "Relax Premium 2.0", 
        "description": "💎 Ultimate PC optimization suite"
    }
}

# Периоды
PERIODS = {
    "day": "1 Day",
    "week": "1 Week", 
    "month": "1 Month",
    "forever": "Forever"
}

# Создание клавиатур
def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛍️ Products"), KeyboardButton(text="👤 Profile")],
            [KeyboardButton(text="🛒 Cart"), KeyboardButton(text="ℹ️ About")],
            [KeyboardButton(text="💬 Support")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Choose an option..."
    )
    return keyboard

def get_profile_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Top Up Balance", callback_data="topup_balance")],
        [InlineKeyboardButton(text="📊 Statistics", callback_data="statistics")],
        [InlineKeyboardButton(text="⚙️ Settings", callback_data="settings")]
    ])
    return keyboard

def get_payment_methods_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 CryptoBot", callback_data="cryptobot_payment")],
        [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_profile")]
    ])
    return keyboard

def get_products_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Relax Pro 2.0", callback_data="product_pro")],
        [InlineKeyboardButton(text="💎 Relax Premium 2.0", callback_data="product_premium")],
        [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_profile")]
    ])
    return keyboard

def get_periods_keyboard(product_type):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"1 Day - ${PRICES[product_type]['day']}", callback_data=f"period_{product_type}_day")],
        [InlineKeyboardButton(text=f"1 Week - ${PRICES[product_type]['week']}", callback_data=f"period_{product_type}_week")],
        [InlineKeyboardButton(text=f"1 Month - ${PRICES[product_type]['month']}", callback_data=f"period_{product_type}_month")],
        [InlineKeyboardButton(text=f"Forever - ${PRICES[product_type]['forever']}", callback_data=f"period_{product_type}_forever")],
        [InlineKeyboardButton(text="🔙 Back", callback_data="back_to_products")]
    ])
    return keyboard

def get_check_payment_keyboard(payment_id):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Check Payment", callback_data=f"check_{payment_id}")],
        [InlineKeyboardButton(text="🔙 Back to Menu", callback_data="back_to_menu")]
    ])
    return keyboard

def get_admin_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика продаж", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🔑 Статус ключей", callback_data="admin_keys")],
        [InlineKeyboardButton(text="💰 Финансовая статистика", callback_data="admin_finance")],
        [InlineKeyboardButton(text="🔄 Обновить данные", callback_data="admin_refresh")]
    ])
    return keyboard

# CryptoBot API
class CryptoBot:
    def __init__(self, token):
        self.token = token
        self.base_url = f"https://pay.crypt.bot/api/"
        self.headers = {
            "Crypto-Pay-API-Token": token,
            "Content-Type": "application/json"
        }

    async def create_invoice(self, amount, currency="USD", description="Product purchase"):
        async with aiohttp.ClientSession() as session:
            url = f"{self.base_url}createInvoice"
            data = {
                "asset": "USDT",
                "amount": str(amount),
                "description": description,
                "hidden_message": "Thank you for your purchase!",
                "paid_btn_name": "callback",
                "paid_btn_url": "https://t.me/your_bot",
                "payload": str(uuid.uuid4()),
                "allow_comments": False,
                "allow_anonymous": False,
                "expires_in": 3600
            }
            
            async with session.post(url, json=data, headers=self.headers) as response:
                result = await response.json()
                return result

    async def get_invoice(self, invoice_id):
        async with aiohttp.ClientSession() as session:
            url = f"{self.base_url}getInvoices?invoice_ids={invoice_id}"
            async with session.get(url, headers=self.headers) as response:
                result = await response.json()
                return result

# Инициализация CryptoBot
cryptobot = CryptoBot(CRYPTOBOT_TOKEN)

# Функции для работы с ключами
def get_random_key(period):
    """Получить случайный неиспользованный ключ для периода"""
    if period in available_keys and available_keys[period]:
        key = random.choice(available_keys[period])
        available_keys[period].remove(key)
        return key
    return None

def calculate_expiry(period):
    """Рассчитать дату истечения срока действия"""
    now = datetime.now()
    if period == 'day':
        return now + timedelta(days=1)
    elif period == 'week':
        return now + timedelta(weeks=1)
    elif period == 'month':
        return now + timedelta(days=30)
    elif period == 'forever':
        return None  # Бессрочный
    return now

def get_sales_statistics():
    """Получить статистику продаж"""
    total_sales = len(used_keys)
    total_revenue = 0
    sales_by_product = {'pro': 0, 'premium': 0}
    sales_by_period = {'day': 0, 'week': 0, 'month': 0, 'forever': 0}
    
    for key_data in used_keys.values():
        product = key_data['product']
        period = key_data['period']
        amount = key_data.get('amount', 0)
        
        total_revenue += amount
        sales_by_product[product] += 1
        sales_by_period[period] += 1
    
    return {
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'sales_by_product': sales_by_product,
        'sales_by_period': sales_by_period
    }

def get_key_statistics():
    """Получить статистику по ключам"""
    total_keys = len(LICENSE_KEYS)
    used_count = len(used_keys)
    available_count = total_keys - used_count
    
    available_by_period = {}
    for period, keys in available_keys.items():
        available_by_period[period] = len(keys)
    
    return {
        'total_keys': total_keys,
        'used_count': used_count,
        'available_count': available_count,
        'available_by_period': available_by_period
    }

# Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    
    # Инициализация данных пользователя
    if user_id not in users_data:
        users_data[user_id] = {
            'username': message.from_user.username,
            'balance': 0.0,
            'orders_count': 0,
            'purchases': []
        }
    
    welcome_text = f"""
✨ *Welcome to Relax Shop!* ✨

Hello, *{user_name}*! 👋

🏪 *Relax* - Your PC Optimization Software Store!

🌟 *Why choose us?*
• 🚀 Fast PC Optimization
• 💰 Best Prices
• 🛡️ Secure Payments
• ⭐ Premium Quality Software

🎯 *What would you like to do?*
"""
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )

# Обработчик команды /admin
@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    user_id = message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await message.answer("❌ У вас нет доступа к админ-панели")
        return
    
    admin_text = """
👨‍💻 *АДМИН ПАНЕЛЬ*

Выберите раздел для просмотра статистики:

📊 *Статистика продаж* - общие данные по продажам
🔑 *Статус ключей* - информация о ключах лицензий
💰 *Финансовая статистика* - доходы и финансы
🔄 *Обновить данные* - актуализировать статистику
"""
    
    await message.answer(
        admin_text,
        reply_markup=get_admin_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )

# Обработчики админ-панели
@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    stats = get_sales_statistics()
    
    # Защита от деления на ноль
    avg_check = stats['total_revenue'] / stats['total_sales'] if stats['total_sales'] > 0 else 0
    
    stats_text = f"""
📊 *СТАТИСТИКА ПРОДАЖ*

💰 *Общая выручка:* ${stats['total_revenue']:.2f}
🛒 *Всего продаж:* {stats['total_sales']}

📦 *Продажи по продуктам:*
• Relax Pro 2.0: {stats['sales_by_product']['pro']} продаж
• Relax Premium 2.0: {stats['sales_by_product']['premium']} продаж

⏰ *Продажи по периодам:*
• 1 День: {stats['sales_by_period']['day']}
• 1 Неделя: {stats['sales_by_period']['week']}
• 1 Месяц: {stats['sales_by_period']['month']}
• Навсегда: {stats['sales_by_period']['forever']}

📈 *Средний чек:* ${avg_check:.2f}
"""
    
    try:
        await callback.message.edit_text(
            stats_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        # Если сообщение не может быть отредактировано, отправляем новое
        await callback.message.answer(
            stats_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    await callback.answer()

@dp.callback_query(F.data == "admin_keys")
async def admin_keys(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    key_stats = get_key_statistics()
    
    # Защита от деления на ноль
    usage_percent = key_stats['used_count'] / key_stats['total_keys'] * 100 if key_stats['total_keys'] > 0 else 0
    
    keys_text = f"""
🔑 *СТАТУС КЛЮЧЕЙ*

📋 *Всего ключей:* {key_stats['total_keys']}
✅ *Использовано:* {key_stats['used_count']}
🟢 *Доступно:* {key_stats['available_count']}

📊 *Доступные ключи по периодам:*
• 1 День: {key_stats['available_by_period']['day']}
• 1 Неделя: {key_stats['available_by_period']['week']}
• 1 Месяц: {key_stats['available_by_period']['month']}
• Навсегда: {key_stats['available_by_period']['forever']}

⚠️ *Процент использования:* {usage_percent:.1f}%
"""
    
    try:
        await callback.message.edit_text(
            keys_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        await callback.message.answer(
            keys_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    await callback.answer()

@dp.callback_query(F.data == "admin_finance")
async def admin_finance(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    stats = get_sales_statistics()
    
    # Расчет доходов по периодам с защитой от ошибок
    day_revenue = (PRICES['pro']['day'] + PRICES['premium']['day']) * stats['sales_by_period']['day']
    week_revenue = (PRICES['pro']['week'] + PRICES['premium']['week']) * stats['sales_by_period']['week']
    month_revenue = (PRICES['pro']['month'] + PRICES['premium']['month']) * stats['sales_by_period']['month']
    forever_revenue = (PRICES['pro']['forever'] + PRICES['premium']['forever']) * stats['sales_by_period']['forever']
    
    finance_text = f"""
💰 *ФИНАНСОВАЯ СТАТИСТИКА*

💵 *Общая выручка:* ${stats['total_revenue']:.2f}

📦 *Доход по продуктам:*
• Relax Pro 2.0: ${sum(PRICES['pro'].values()) * stats['sales_by_product']['pro']:.2f}
• Relax Premium 2.0: ${sum(PRICES['premium'].values()) * stats['sales_by_product']['premium']:.2f}

⏰ *Доход по периодам:*
• 1 День: ${day_revenue:.2f}
• 1 Неделя: ${week_revenue:.2f}
• 1 Месяц: ${month_revenue:.2f}
• Навсегда: ${forever_revenue:.2f}

🎯 *Прогноз месячного дохода:* ${stats['total_revenue'] * 4:.2f}
"""
    
    try:
        await callback.message.edit_text(
            finance_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        await callback.message.answer(
            finance_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    await callback.answer()

@dp.callback_query(F.data == "admin_refresh")
async def admin_refresh(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    await callback.answer("✅ Данные обновлены", show_alert=True)
    
    # Переотправляем основное меню админ-панели
    admin_text = """
👨‍💻 *АДМИН ПАНЕЛЬ*

Выберите раздел для просмотра статистики:

📊 *Статистика продаж* - общие данные по продажам
🔑 *Статус ключей* - информация о ключах лицензий
💰 *Финансовая статистика* - доходы и финансы
🔄 *Обновить данные* - актуализировать статистику
"""
    
    try:
        await callback.message.edit_text(
            admin_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        await callback.message.answer(
            admin_text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )

# Обработчик кнопки Profile
@dp.message(F.text == "👤 Profile")
async def show_profile(message: types.Message):
    user_id = message.from_user.id
    user_data = users_data.get(user_id, {})
    
    profile_text = f"""
👤 *PROFILE* 👤

▫️ *ID:* `{user_id}`
▫️ *Username:* @{message.from_user.username or 'Not set'}
▫️ *Name:* {message.from_user.first_name}

💰 *Balance:* `${user_data.get('balance', 0):.2f}`
📦 *Orders:* {user_data.get('orders_count', 0)}

📊 *Account Status:* 🟢 Active
"""
    
    await message.answer(
        profile_text,
        reply_markup=get_profile_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )

# Обработчик пополнения баланса
@dp.callback_query(F.data == "topup_balance")
async def topup_balance(callback: types.CallbackQuery):
    payment_methods_text = """
💳 *SELECT PAYMENT METHOD*

Choose how you want to pay:

🔸 *CryptoBot* - Pay with cryptocurrency (USDT)
• Fast and secure
• Low fees
• Instant processing

_Select payment method below:_
"""
    
    await callback.message.edit_text(
        payment_methods_text,
        reply_markup=get_payment_methods_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

# Обработчик выбора CryptoBot
@dp.callback_query(F.data == "cryptobot_payment")
async def select_cryptobot(callback: types.CallbackQuery):
    products_text = """
🛍️ *SELECT PRODUCT*

Choose the product you want to purchase:

🚀 *Relax Pro 2.0*
Professional PC optimization tool

💎 *Relax Premium 2.0* 
Ultimate PC optimization suite

_Select product below:_
"""
    
    await callback.message.edit_text(
        products_text,
        reply_markup=get_products_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

# Обработчик выбора продукта
@dp.callback_query(F.data.startswith("product_"))
async def select_product(callback: types.CallbackQuery):
    product_type = callback.data.split("_")[1]  # pro or premium
    product_info = PRODUCT_INFO[product_type]
    
    periods_text = f"""
🛒 *{product_info['name']}*

{product_info['description']}

💰 *Prices:*
"""
    
    # Добавляем цены для выбранного продукта
    for period, price in PRICES[product_type].items():
        periods_text += f"• {PERIODS[period]}: `${price}`\n"
    
    periods_text += "\n_Select license period below:_"
    
    await callback.message.edit_text(
        periods_text,
        reply_markup=get_periods_keyboard(product_type),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

# Обработчик выбора периода
@dp.callback_query(F.data.startswith("period_"))
async def select_period(callback: types.CallbackQuery):
    data_parts = callback.data.split("_")
    product_type = data_parts[1]  # pro or premium
    period = data_parts[2]        # day, week, month, forever
    
    product_info = PRODUCT_INFO[product_type]
    amount = PRICES[product_type][period]
    
    # Проверяем наличие ключей
    if period not in available_keys or not available_keys[period]:
        await callback.message.edit_text(
            "❌ *Sorry, keys for this period are temporarily unavailable.*\n\nPlease try another period or contact support.",
            parse_mode=ParseMode.MARKDOWN
        )
        await callback.answer()
        return
    
    # Создаем инвойс в CryptoBot
    try:
        invoice_result = await cryptobot.create_invoice(
            amount=amount,
            description=f"{product_info['name']} - {PERIODS[period]} license"
        )
        
        if invoice_result.get('ok'):
            invoice = invoice_result['result']
            payment_id = str(uuid.uuid4())
            
            # Сохраняем информацию о платеже
            pending_payments[payment_id] = {
                'user_id': callback.from_user.id,
                'product': product_type,
                'period': period,
                'amount': amount,
                'invoice_id': invoice['invoice_id'],
                'pay_url': invoice['pay_url'],
                'created_at': time.time()
            }
            
            payment_text = f"""
💳 *PAYMENT INVOICE*

📦 *Product:* {product_info['name']}
⏰ *License Period:* {PERIODS[period]}
💵 *Amount:* `${amount}`

🔗 *Payment Link:*
{invoice['pay_url']}

⚠️ *Please pay within 1 hour*
📱 *Send exact amount:* `${amount} USDT`

_After payment, click the button below to verify:_
"""
            
            await callback.message.edit_text(
                payment_text,
                reply_markup=get_check_payment_keyboard(payment_id),
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await callback.message.edit_text(
                "❌ *Error creating payment invoice*\n\nPlease try again later.",
                parse_mode=ParseMode.MARKDOWN
            )
            
    except Exception as e:
        logger.error(f"Error creating invoice: {e}")
        await callback.message.edit_text(
            "❌ *Payment system error*\n\nPlease try again later.",
            parse_mode=ParseMode.MARKDOWN
        )
    
    await callback.answer()

# Обработчик проверки платежа
@dp.callback_query(F.data.startswith("check_"))
async def check_payment(callback: types.CallbackQuery):
    payment_id = callback.data.split("_")[1]
    
    if payment_id not in pending_payments:
        await callback.answer("Payment not found or expired", show_alert=True)
        return
    
    payment_data = pending_payments[payment_id]
    
    try:
        # Проверяем статус инвойса в CryptoBot
        invoice_result = await cryptobot.get_invoice(payment_data['invoice_id'])
        
        if invoice_result.get('ok') and invoice_result['result']['items']:
            invoice = invoice_result['result']['items'][0]
            
            if invoice['status'] == 'paid':
                # Платеж успешен - выдаем ключ
                user_id = callback.from_user.id
                product_info = PRODUCT_INFO[payment_data['product']]
                
                # Получаем случайный ключ
                license_key = get_random_key(payment_data['period'])
                
                if not license_key:
                    await callback.answer("No keys available. Contact support.", show_alert=True)
                    return
                
                # Сохраняем информацию о использованном ключе
                used_keys[license_key] = {
                    'user_id': user_id,
                    'product': payment_data['product'],
                    'period': payment_data['period'],
                    'amount': payment_data['amount'],
                    'used_at': datetime.now(),
                    'expires_at': calculate_expiry(payment_data['period'])
                }
                
                # Обновляем данные пользователя
                if user_id not in users_data:
                    users_data[user_id] = {'balance': 0.0, 'orders_count': 0, 'purchases': []}
                
                users_data[user_id]['orders_count'] += 1
                users_data[user_id]['purchases'].append({
                    'product': payment_data['product'],
                    'period': payment_data['period'],
                    'amount': payment_data['amount'],
                    'license_key': license_key,
                    'paid_at': datetime.now()
                })
                
                # Формируем сообщение об успехе
                expiry_info = ""
                if payment_data['period'] != 'forever':
                    expiry_date = used_keys[license_key]['expires_at'].strftime("%Y-%m-%d %H:%M")
                    expiry_info = f"⏰ *Expires:* {expiry_date}\n"
                
                success_text = f"""
✅ *PAYMENT SUCCESSFUL!*

🎉 Thank you for your purchase!

📦 *Product:* {product_info['name']}
⏰ *License Period:* {PERIODS[payment_data['period']]}
💰 *Amount Paid:* `${payment_data['amount']}`
🔑 *License Key:* `{license_key}`
{expiry_info}
📝 *Instructions:*
1. Download the software from our website
2. Enter this license key during installation
3. Enjoy optimized PC performance!

💬 For support: @your_support
"""
                
                await callback.message.edit_text(
                    success_text,
                    parse_mode=ParseMode.MARKDOWN
                )
                
                # Удаляем из ожидающих платежей
                del pending_payments[payment_id]
                
            else:
                # Платеж еще не прошел
                await callback.answer("Payment not completed yet. Please wait and try again.", show_alert=True)
        else:
            await callback.answer("Error checking payment. Please try again.", show_alert=True)
            
    except Exception as e:
        logger.error(f"Error checking payment: {e}")
        await callback.answer("System error. Please try again later.", show_alert=True)

# Обработчики кнопок назад (остальные функции остаются такими же)
@dp.callback_query(F.data == "back_to_profile")
async def back_to_profile(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_data = users_data.get(user_id, {})
    
    profile_text = f"""
👤 *PROFILE* 👤

▫️ *ID:* `{user_id}`
▫️ *Username:* @{callback.from_user.username or 'Not set'}
▫️ *Name:* {callback.from_user.first_name}

💰 *Balance:* `${user_data.get('balance', 0):.2f}`
📦 *Orders:* {user_data.get('orders_count', 0)}

📊 *Account Status:* 🟢 Active
"""
    
    await callback.message.edit_text(
        profile_text,
        reply_markup=get_profile_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

@dp.callback_query(F.data == "back_to_products")
async def back_to_products(callback: types.CallbackQuery):
    products_text = """
🛍️ *SELECT PRODUCT*

Choose the product you want to purchase:

🚀 *Relax Pro 2.0*
Professional PC optimization tool

💎 *Relax Premium 2.0* 
Ultimate PC optimization suite

_Select product below:_
"""
    
    await callback.message.edit_text(
        products_text,
        reply_markup=get_products_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery):
    user_name = callback.from_user.first_name
    
    welcome_text = f"""
✨ *Welcome to Relax Shop!* ✨

Hello, *{user_name}*! 👋

🏪 *Relax* - Your PC Optimization Software Store!

🎯 *What would you like to do?*
"""
    
    await callback.message.edit_text(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

# Обработчики других кнопок (Products, Cart, About, Support остаются без изменений)
@dp.message(F.text == "🛍️ Products")
async def show_products(message: types.Message):
    products_text = """
🛍️ *OUR PRODUCTS*

🚀 *Relax Pro 2.0*
Professional PC optimization tool
• Boost performance
• Clean registry
• Optimize startup

💎 *Relax Premium 2.0*
Ultimate PC optimization suite  
• All Pro features +
• Real-time monitoring
• Advanced optimization
• Priority support

_Use Profile → Top Up Balance to purchase_
"""
    await message.answer(products_text, parse_mode=ParseMode.MARKDOWN)

@dp.message(F.text == "🛒 Cart")
async def show_cart(message: types.Message):
    cart_text = """
🛒 *YOUR CART*

📦 Your cart is empty
💡 Go to Profile → Top Up Balance to purchase products!
"""
    await message.answer(cart_text, parse_mode=ParseMode.MARKDOWN)

@dp.message(F.text == "ℹ️ About")
async def show_about(message: types.Message):
    about_text = """
🏪 *ABOUT RELAX SHOP*

We provide professional PC optimization software to enhance your computer's performance and speed.

🌟 *Our Products:*
• Relax Pro 2.0 - Essential optimization
• Relax Premium 2.0 - Complete optimization suite

🛡️ *100% Safe and Legal*
"""
    await message.answer(about_text, parse_mode=ParseMode.MARKDOWN)

@dp.message(F.text == "💬 Support")
async def show_support(message: types.Message):
    support_text = """
💬 *SUPPORT*

📞 *Contact us:*
• Email: support@relax-shop.com
• Telegram: @relax_support

🕒 *Working hours:*
Monday - Sunday: 24/7

*We're here to help!* 🤝
"""
    await message.answer(support_text, parse_mode=ParseMode.MARKDOWN)

# Обработчик статистики и настроек
@dp.callback_query(F.data.in_(['statistics', 'settings']))
async def process_other_buttons(callback: types.CallbackQuery):
    if callback.data == 'statistics':
        user_data = users_data.get(callback.from_user.id, {})
        text = f"""
📊 *STATISTICS*

📈 *Your activity:*
• Total orders: {user_data.get('orders_count', 0)}
• Success rate: 100%
• Member since: Today 🎉

🏆 *Achievements:*
• 🥇 New Customer
• ⭐ Active User
"""
    else:  # settings
        text = """
⚙️ *SETTINGS*

🔔 *Notifications:* ✅ Enabled
🌐 *Language:* English
💰 *Currency:* USD
🎨 *Theme:* Dark

*More settings coming soon!*
"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_profile_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    await callback.answer()

# Обработчик всех сообщений
@dp.message()
async def echo_message(message: types.Message):
    await message.answer(
        "🤖 Please use the buttons below to navigate through the bot!",
        reply_markup=get_main_keyboard()
    )

# Запуск бота
async def main():
    print("🟢 Bot Relax is starting...")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
