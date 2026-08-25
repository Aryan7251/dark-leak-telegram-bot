import asyncio
import logging
import os
from dotenv import load_dotenv
from aiohttp import web

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    LabeledPrice,
    PreCheckoutQuery,
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)

# Load environment variables
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID_STR = os.getenv("CHANNEL_ID", "0").strip()
STARS_PRICE_STR = os.getenv("STARS_PRICE", "50").strip()
PORT = int(os.getenv("PORT", "8080"))

try:
    raw_id = int(CHANNEL_ID_STR)
    # Telegram Channels/Supergroups start with -100
    if raw_id > 0:
        CHANNEL_ID = -int(f"100{raw_id}") if not str(raw_id).startswith("100") else -raw_id
    else:
        CHANNEL_ID = raw_id
except ValueError:
    CHANNEL_ID = 0

try:
    STARS_PRICE = int(STARS_PRICE_STR)
except ValueError:
    STARS_PRICE = 50

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# --- Stylish Templates ---

PROMO_TEMPLATE = f"""
🎬 <b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>
🔥 <b>DARK LEAK [PRE-REGISTRATION]</b> 🔥
🎬 <b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

⏳ <b>Premiere Date:</b> <code>16 September</code>
⚡️ <b>Access Type:</b> <code>Exclusive VIP Private Channel</code>
💎 <b>Entry Fee:</b> <code>⭐️ {STARS_PRICE} Telegram Stars</code>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌟 <b>WHAT YOU WILL GET INSIDE:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ <b>Full Uncut High-Quality Leak</b> (Premiere on 16 Sept)
✅ <b>Instant Direct Downloads & Fast CDN Links</b>
✅ <b>Private VIP Channel Access</b>
✅ <b>Strictly 1-Person Single Entry Pass (Anti-Leak Safe)</b>

<blockquote>⚠️ <b>IMPORTANT NOTE:</b>
Public release will <b>NOT</b> be available. Only verified VIP members with Pre-Registration will get access on 16 September!</blockquote>

👇 <i>Click the button below to pre-register and lock your spot!</i>
"""

SUCCESS_TEMPLATE = """
🎉 <b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>
✅ <b>PRE-REGISTRATION CONFIRMED!</b>
🎉 <b>━━━━━━━━━━━━━━━━━━━━━━━━━━━━</b>

🔥 Welcome! Your spot for <b>DARK Leak (16 September)</b> is officially locked!

🔗 <b>Your Private VIP Channel Access Link:</b>
👉 {invite_link}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 <b>Important Guidelines:</b>
• <i>This link is single-use and exclusive to your account.</i>
• <i>Join immediately so your slot is verified.</i>
• <i>Full media and exclusive files will drop on <b>16 September</b> inside the channel!</i>

🚀 <b>Click the link above to join now!</b>
"""


# --- Keyboards ---
def get_main_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"⭐️ Pre-Register Now ({STARS_PRICE} Stars)",
                    callback_data="buy_stars"
                )
            ],
            [
                InlineKeyboardButton(
                    text="ℹ️ More Details",
                    callback_data="info"
                )
            ]
        ]
    )
    return keyboard


# --- Handlers ---

@dp.message(CommandStart())
async def start_command(message: Message):
    """Handles the /start command and shows the high-converting promo."""
    await message.answer(
        text=PROMO_TEMPLATE,
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "info")
async def info_callback(callback: CallbackQuery):
    await callback.answer()
    info_text = (
        "ℹ️ <b>About DARK Leak (16 September):</b>\n\n"
        "• Content will be uploaded directly to the VIP channel on 16 Sept.\n"
        "• Once paid, you will receive an exclusive single-use invite link.\n"
        "• Telegram Stars payment is 100% secure and instant."
    )
    await callback.message.answer(info_text, parse_mode="HTML")


@dp.callback_query(F.data == "buy_stars")
async def buy_stars_callback(callback: CallbackQuery):
    """Sends the Stars Invoice when user clicks Pre-Register."""
    await callback.answer()
    
    prices = [LabeledPrice(label="⭐️ VIP Pre-Registration (DARK Leak)", amount=STARS_PRICE)]
    
    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title="🎬 DARK Leak Pre-Registration (16 Sept)",
        description=f"Lock your access to the exclusive VIP channel. Full leak drops on 16 September!",
        payload=f"dark_leak_pre_reg_{callback.from_user.id}",
        currency="XTR",  # Telegram Stars Currency
        prices=prices,
        provider_token="",  # Blank for Telegram Stars
        start_parameter="dark-leak-access"
    )


@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    """Confirms that the bot is ready to fulfill the order."""
    logger.info(f"Received PreCheckoutQuery from user {pre_checkout_query.from_user.id}")
    await pre_checkout_query.answer(ok=True)


@dp.message(F.successful_payment)
async def process_successful_payment(message: Message):
    """Fulfills order after successful Stars payment."""
    user_id = message.from_user.id
    user_name = message.from_user.full_name or message.from_user.username or f"User {user_id}"
    payment_info = message.successful_payment
    
    logger.info(
        f"Payment successful: User {user_id} paid {payment_info.total_amount} {payment_info.currency} "
        f"(Charge ID: {payment_info.telegram_payment_charge_id})"
    )

    try:
        # Generate 1-time single use invite link (member_limit=1)
        invite = await bot.create_chat_invite_link(
            chat_id=CHANNEL_ID,
            member_limit=1,
            name=f"VIP_{user_id}_{user_name[:15]}"
        )
        
        response_text = SUCCESS_TEMPLATE.format(invite_link=invite.invite_link)
        
        # Link button for smooth 1-tap join
        join_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🚀 Join VIP Channel", url=invite.invite_link)]
            ]
        )
        
        await message.answer(
            text=response_text,
            reply_markup=join_kb,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Failed to create invite link: {e}")
        await message.answer(
            "⚠️ <b>Payment Received!</b>\n\n"
            "Payment verify ho gaya hai par invite link generate karne me dikkat aayi.\n"
            "Admin ko message karein aur apna Payment ID share karein:\n"
            f"<code>Charge ID: {payment_info.telegram_payment_charge_id}</code>",
            parse_mode="HTML"
        )


# --- Keep-Alive Health Check Web Server for Free Cloud Hosts (Render/Koyeb) ---
async def health_check(request):
    return web.Response(text="Bot is running 24/7!", status=200)

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info(f"Health check web server running on port {PORT}")


async def main():
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.error("BOT_TOKEN is missing! Please edit .env file or Environment Variables.")
        print("\n❌ ERROR: BOT_TOKEN set karein pehle!\n")
        return
        
    if CHANNEL_ID == 0:
        logger.warning("CHANNEL_ID is not configured properly!")

    print("=" * 50)
    print("🚀 Telegram Stars Channel Access Bot Started (24/7 Ready)!")
    print(f"⭐️ Price: {STARS_PRICE} Stars | Channel ID: {CHANNEL_ID}")
    print("=" * 50)
    
    # Start Keep-Alive Server
    await start_web_server()
    
    # Drop pending updates & start polling
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\nBot stopped by user.")
