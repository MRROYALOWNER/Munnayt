import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import html
import json
import logging
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = (
    os.getenv("BOT_TOKEN")
    or "9092954772:AAFpq9_MDc5hDzcNCQOXkg12e7vPEJX5_dw"
).strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "5300458939"))
PORT = int(os.getenv("PORT", "10000"))

RENDER_EXTERNAL_URL = (os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
KEEP_ALIVE_INTERVAL = int(os.getenv("KEEP_ALIVE_INTERVAL", "240"))

UPI_ID = (os.getenv("UPI_ID") or "").strip()
UPI_NAME = (os.getenv("UPI_NAME") or "UGESH Store").strip()
DEFAULT_QR_URL = (os.getenv("QR_CODE_URL") or "").strip()

# 4 minutes auto-delete timer (in seconds)
AUTO_DELETE_SECONDS = 240

STATE_FILE = "bot_state.json"

RAW_BASE = "https://raw.githubusercontent.com/jajffkaudh-hue/Kushal96/main/Video"

PHOTO_FILES = [
    "IMG_20261121_204600_168.jpg",
    "IMG_20261121_204603_721.jpg",
    "IMG_20261121_204849_819.jpg",
    "IMG_20261121_204859_639.jpg",
    "IMG_20261121_204931_068.jpg",
    "IMG_20261121_205105_911.jpg",
    "IMG_20261121_205405_922.jpg",
    "IMG_20261121_205428_884.jpg",
    "IMG_20261121_205434_054.jpg",
    "IMG_20261121_205435_772.jpg",
]

PRICES = [150, 180, 199, 249, 299]

BUTTON_STYLES = {
    "primary": "Blue (Primary)",
    "success": "Green (Success)",
    "danger": "Red (Danger)",
    "default": "Default",
}

# Telegram Premium Custom Emoji IDs (19 IDs)
PREMIUM_EMOJI_IDS = [
    "6271791595314483981",  # 0: sparkle / welcome
    "6269129909591873567",  # 1: user
    "6269089154647200653",  # 2: username / globe
    "6271496672795168606",  # 3: chat id / tag
    "6073375582391899017",  # 4: admin / tools
    "6140740125795027085",  # 5: box / pack
    "4956436416142771580",  # 6: text / note
    "4956436416142771580",  # 7: price / money
    "4958928536556536627",  # 8: qr / payment
    "4956722293460960020",  # 9: order / receipt
    "4956720180337050608",  # 10: bank / upi
    "4956250031741993892",  # 11: check / alert
    "4958534696645428119",  # 12: complain / megaphone
    "4956420859771225351",  # 13: guide / book
    "4958714479681471536",  # 14: timer / auto-delete
    "4956601110958703616",  # 15: color / palette
    "4958617898751886363",  # 16: button / star
    "4956222745814762495",  # 17: fire / hot
    "6120898777046847624",  # 18: crown / vip
]

DEFAULT_PREMIUM_EMOJIS = {
    "sparkle": PREMIUM_EMOJI_IDS[0],
    "user": PREMIUM_EMOJI_IDS[1],
    "globe": PREMIUM_EMOJI_IDS[2],
    "id": PREMIUM_EMOJI_IDS[3],
    "admin": PREMIUM_EMOJI_IDS[4],
    "box": PREMIUM_EMOJI_IDS[5],
    "note": PREMIUM_EMOJI_IDS[6],
    "money": PREMIUM_EMOJI_IDS[7],
    "qr": PREMIUM_EMOJI_IDS[8],
    "order": PREMIUM_EMOJI_IDS[9],
    "bank": PREMIUM_EMOJI_IDS[10],
    "check": PREMIUM_EMOJI_IDS[11],
    "complain": PREMIUM_EMOJI_IDS[12],
    "guide": PREMIUM_EMOJI_IDS[13],
    "timer": PREMIUM_EMOJI_IDS[14],
    "color": PREMIUM_EMOJI_IDS[15],
    "star": PREMIUM_EMOJI_IDS[16],
    "fire": PREMIUM_EMOJI_IDS[17],
    "crown": PREMIUM_EMOJI_IDS[18],
}

DEFAULT_SLOTS = [
    {
        "num_label": "1st",
        "badge": "",
        "style": "primary",
        "button_name": "Black Pack",
        "text": "Special drop. Tap payment below to scan QR & confirm.",
        "price": 150,
        "qr": "",
        "media_type": "",
        "media_value": "",
    },
    {
        "num_label": "2nd",
        "badge": "",
        "style": "danger",
        "button_name": "Orange Pack",
        "text": "Instant drop. Scan QR code after clicking payment.",
        "price": 180,
        "qr": "",
        "media_type": "",
        "media_value": "",
    },
    {
        "num_label": "3rd",
        "badge": "",
        "style": "success",
        "button_name": "Green Pack",
        "text": "Premium pack. Complete QR payment & check status.",
        "price": 199,
        "qr": "",
        "media_type": "",
        "media_value": "",
    },
    {
        "num_label": "4th",
        "badge": "",
        "style": "primary",
        "button_name": "Blue Pack",
        "text": "Featured drop. Fast admin verification available.",
        "price": 249,
        "qr": "",
        "media_type": "",
        "media_value": "",
    },
    {
        "num_label": "5th",
        "badge": "",
        "style": "danger",
        "button_name": "Yellow/Purple Pack",
        "text": "Combo drop. Tap payment to get QR code.",
        "price": 299,
        "qr": "",
        "media_type": "",
        "media_value": "",
    },
]

DEFAULT_HOW_TO_USE = (
    "<b>HOW TO USE THIS BOT</b>\n\n"
    "1. Neeche diye gaye buttons mein se apna option chunein.\n"
    "2. Photos/Video aur details check karke <b>Payment</b> button par click karein.\n"
    "3. QR code scan karke payment karein aur <b>Check Payment</b> dabayein.\n"
    "4. Koi problem aaye toh neeche <b>Complain</b> button se admin ko message bhejein.\n\n"
    "<i>Note: Photos aur pack messages 4 minute baad auto-delete ho jaate hain.</i>"
)

DEFAULT_STATE = {
    "admin_chat_id": ADMIN_ID,
    "welcome_text": (
        "{em_sparkle} <b>WELCOME, {mention}!</b> {em_crown}\n\n"
        "{em_user} <b>User:</b> {mention}\n"
        "{em_globe} <b>Username:</b> {username}\n"
        "{em_id} <b>Chat ID:</b> <code>{chat_id}</code>\n\n"
        "{em_star} Neeche diye gaye buttons mein se kisi par click karein:"
    ),
    "how_to_use_text": DEFAULT_HOW_TO_USE,
    "global_qr": "",
    "premium_emojis": DEFAULT_PREMIUM_EMOJIS,
    "slots": DEFAULT_SLOTS,
}


def format_premium_emoji(emoji_id: str, fallback: str) -> str:
    eid = (emoji_id or "").strip()
    if eid.isdigit():
        return f'<tg-emoji emoji-id="{eid}">{html.escape(fallback)}</tg-emoji>'
    return fallback


def strip_tg_emojis(text: str) -> str:
    return re.sub(r"<tg-emoji\b[^>]*>(.*?)</tg-emoji>", r"\1", text, flags=re.DOTALL)


def get_emoji_pack(state: dict, plain_fallback: bool = False) -> dict[str, str]:
    pe = state.get("premium_emojis") if isinstance(state, dict) else {}
    pe = pe if isinstance(pe, dict) else {}
    fallbacks = {
        "sparkle": "✨",
        "user": "👤",
        "globe": "🌐",
        "id": "🆔",
        "admin": "🛠️",
        "box": "📦",
        "note": "📝",
        "money": "💰",
        "qr": "📲",
        "order": "🧾",
        "bank": "🏦",
        "check": "✅",
        "complain": "📢",
        "guide": "📖",
        "timer": "⏳",
        "color": "🎨",
        "star": "⭐",
        "fire": "🔥",
        "crown": "👑",
    }
    if plain_fallback:
        return fallbacks
    return {
        key: format_premium_emoji(pe.get(key, DEFAULT_PREMIUM_EMOJIS[key]), fb)
        for key, fb in fallbacks.items()
    }


def get_target_admin_chat_id(state: dict) -> int:
    raw_cid = state.get("admin_chat_id")
    try:
        val = int(raw_cid)
        if val != 0:
            return val
    except Exception:
        pass
    return ADMIN_ID


def is_authorized_admin(user_id: int, state: dict) -> bool:
    if user_id == ADMIN_ID and ADMIN_ID != 0:
        return True
    target_cid = get_target_admin_chat_id(state)
    if user_id == target_cid and target_cid != 0:
        return True
    return False


def load_state() -> dict:
    if not os.path.exists(STATE_FILE):
        return json.loads(json.dumps(DEFAULT_STATE))
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        out = json.loads(json.dumps(DEFAULT_STATE))
        if isinstance(raw, dict):
            try:
                cid = int(raw.get("admin_chat_id"))
                if cid != 0:
                    out["admin_chat_id"] = cid
            except Exception:
                pass
            if isinstance(raw.get("welcome_text"), str) and raw["welcome_text"].strip():
                out["welcome_text"] = raw["welcome_text"]
            if isinstance(raw.get("how_to_use_text"), str) and raw["how_to_use_text"].strip():
                out["how_to_use_text"] = raw["how_to_use_text"]
            if isinstance(raw.get("global_qr"), str):
                out["global_qr"] = raw["global_qr"]
            pe = raw.get("premium_emojis")
            if isinstance(pe, dict):
                for k, v in pe.items():
                    if isinstance(v, str) and v.strip().isdigit():
                        out["premium_emojis"][k] = v.strip()
            slots = raw.get("slots")
            if isinstance(slots, list) and len(slots) == 5:
                for idx in range(5):
                    if isinstance(slots[idx], dict):
                        out["slots"][idx].update(slots[idx])
        return out
    except Exception as e:
        logger.warning(f"State load fallback: {e}")
        return json.loads(json.dumps(DEFAULT_STATE))


def save_state(state: dict) -> None:
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"State save failed: {e}")


async def safe_reply_text(
    message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    disable_web_page_preview: bool = False,
):
    try:
        return await message.reply_text(
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )
    except Exception as exc:
        logger.warning(f"HTML reply fallback triggered: {exc}")
        cleaned = strip_tg_emojis(text)
        return await message.reply_text(
            text=cleaned,
            parse_mode="HTML",
            reply_markup=reply_markup,
            disable_web_page_preview=disable_web_page_preview,
        )


async def _delete_messages_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    job_data = context.job.data if context.job else None
    if not isinstance(job_data, dict):
        return
    chat_id = job_data.get("chat_id")
    msg_ids = job_data.get("message_ids") or []
    if not chat_id or not msg_ids:
        return
    for mid in msg_ids:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=mid)
        except Exception:
            pass


async def _async_sleep_delete(
    bot, chat_id: int, msg_ids: list[int], delay: int = AUTO_DELETE_SECONDS
) -> None:
    await asyncio.sleep(delay)
    for mid in msg_ids:
        try:
            await bot.delete_message(chat_id=chat_id, message_id=mid)
        except Exception:
            pass


def schedule_auto_delete(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    message_ids: list[int],
    delay: int = AUTO_DELETE_SECONDS,
) -> None:
    valid_ids = [m for m in message_ids if isinstance(m, int) and m > 0]
    if not valid_ids:
        return
    if context.job_queue is not None:
        context.job_queue.run_once(
            _delete_messages_job,
            when=delay,
            data={"chat_id": chat_id, "message_ids": valid_ids},
        )
    else:
        asyncio.create_task(
            _async_sleep_delete(context.bot, chat_id, valid_ids, delay)
        )


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path in ("/", "/health"):
            body = b'{"status":"ok","bot":"24x7-active"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args) -> None:
        return


def _self_ping_loop(base_url: str, interval: int) -> None:
    url = f"{base_url}/health"
    while True:
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                logger.debug(f"Keep-alive ping: {resp.status}")
        except Exception as e:
            logger.debug(f"Keep-alive skipped: {e}")
        threading.Event().wait(max(60, interval))


def start_24x7_server(port: int) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logger.info(f"24/7 HTTP server running on port {port}...")
    if RENDER_EXTERNAL_URL:
        threading.Thread(
            target=_self_ping_loop,
            args=(RENDER_EXTERNAL_URL, KEEP_ALIVE_INTERVAL),
            daemon=True,
        ).start()


def make_styled_button(
    text: str,
    callback_data: str,
    style: str | None = None,
    custom_emoji_id: str | None = None,
) -> InlineKeyboardButton:
    clean_text = text.strip()
    kwargs: dict = {}
    if style in ("primary", "success", "danger"):
        kwargs["style"] = style
    eid = str(custom_emoji_id).strip() if custom_emoji_id is not None else ""
    if eid.isdigit():
        kwargs["icon_custom_emoji_id"] = eid
    if kwargs:
        try:
            return InlineKeyboardButton(
                text=clean_text,
                callback_data=callback_data,
                api_kwargs=kwargs,
            )
        except Exception:
            pass
    return InlineKeyboardButton(text=clean_text, callback_data=callback_data)


def build_five_numbered_buttons(state: dict) -> InlineKeyboardMarkup:
    slots = state.get("slots") or DEFAULT_SLOTS
    pe = state.get("premium_emojis") or DEFAULT_PREMIUM_EMOJIS
    rows = []
    for idx, slot in enumerate(slots):
        b_name = str(slot.get("button_name") or f"Pack {idx + 1}").strip()
        rows.append(
            [
                make_styled_button(
                    text=b_name,
                    callback_data=f"slot_pick:{idx}",
                    style=slot.get("style"),
                    custom_emoji_id=PREMIUM_EMOJI_IDS[idx % len(PREMIUM_EMOJI_IDS)],
                )
            ]
        )

    rows.append(
        [
            make_styled_button(
                text="Complain",
                callback_data="user_complain",
                style="danger",
                custom_emoji_id=pe.get("complain"),
            ),
            make_styled_button(
                text="Guide",
                callback_data="how_to_use",
                style="primary",
                custom_emoji_id=pe.get("guide"),
            ),
        ]
    )
    return InlineKeyboardMarkup(rows)


def build_single_payment_button(
    slot_idx: int,
    price: int,
    style: str | None = "success",
    state: dict | None = None,
) -> InlineKeyboardMarkup:
    pe = (state or {}).get("premium_emojis") or DEFAULT_PREMIUM_EMOJIS
    return InlineKeyboardMarkup(
        [
            [
                make_styled_button(
                    text=f"Payment ₹{price}",
                    callback_data=f"pay_slot:{slot_idx}",
                    style=style if style in ("primary", "success", "danger") else "success",
                    custom_emoji_id=pe.get("money"),
                )
            ],
            [
                make_styled_button(
                    text="Back",
                    callback_data="go_back",
                    style="danger",
                    custom_emoji_id=pe.get("sparkle"),
                ),
            ],
        ]
    )


def build_qr_back_check_keyboard(
    order_id: str, state: dict | None = None
) -> InlineKeyboardMarkup:
    pe = (state or {}).get("premium_emojis") or DEFAULT_PREMIUM_EMOJIS
    return InlineKeyboardMarkup(
        [
            [
                make_styled_button(
                    text="Back",
                    callback_data="go_back",
                    style="danger",
                    custom_emoji_id=pe.get("sparkle"),
                ),
                make_styled_button(
                    text="Check Payment",
                    callback_data=f"check_pay:{order_id}",
                    style="success",
                    custom_emoji_id=pe.get("check"),
                ),
            ]
        ]
    )


def get_qr_media(state: dict, slot: dict, amount: int, order_id: str) -> str:
    custom_qr = (slot.get("qr") or state.get("global_qr") or DEFAULT_QR_URL or "").strip()
    if custom_qr:
        return custom_qr
    if UPI_ID:
        upi_uri = (
            f"upi://pay?pa={urllib.parse.quote(UPI_ID)}"
            f"&pn={urllib.parse.quote(UPI_NAME)}"
            f"&am={amount}&cu=INR&tn={urllib.parse.quote(order_id)}"
        )
        return (
            "https://api.qrserver.com/v1/create-qr-code/?size=400x400&data="
            + urllib.parse.quote(upi_uri)
        )
    payload = f"ORDER:{order_id}|AMOUNT:INR {amount}"
    return (
        "https://api.qrserver.com/v1/create-qr-code/?size=400x400&data="
        + urllib.parse.quote(payload)
    )


async def send_three_random_photos_group(
    target_message, caption_for_group: str = ""
) -> list[int]:
    chosen = random.sample(PHOTO_FILES, k=min(3, len(PHOTO_FILES)))
    urls = [f"{RAW_BASE}/{fname}" for fname in chosen]
    sent_ids: list[int] = []
    media = []
    for i, u in enumerate(urls):
        if i == len(urls) - 1 and caption_for_group:
            media.append(
                InputMediaPhoto(media=u, caption=caption_for_group, parse_mode="HTML")
            )
        else:
            media.append(InputMediaPhoto(media=u))
    try:
        msgs = await target_message.reply_media_group(media=media)
        sent_ids.extend([m.message_id for m in msgs if m and m.message_id])
    except Exception as e:
        logger.warning(f"3x media group send fallback: {e}")
        for u in urls:
            try:
                m = await target_message.reply_photo(photo=u)
                if m and m.message_id:
                    sent_ids.append(m.message_id)
            except Exception:
                pass
    return sent_ids


async def send_slot_custom_or_default_media(
    target_message, slot: dict, em: dict[str, str]
) -> list[int]:
    m_type = (slot.get("media_type") or "").strip().lower()
    m_val = (slot.get("media_value") or "").strip()
    if m_type == "video" and m_val:
        try:
            msg = await target_message.reply_video(
                video=m_val,
                caption=f"{em['fire']} <b>Product Video</b> {em['crown']}",
                parse_mode="HTML",
            )
            return [msg.message_id] if msg and msg.message_id else []
        except Exception as e:
            logger.warning(f"Custom video send fallback: {e}")
    elif m_type == "photo" and m_val:
        try:
            msg = await target_message.reply_photo(
                photo=m_val,
                caption=f"{em['star']} <b>Product Photo</b> {em['crown']}",
                parse_mode="HTML",
            )
            return [msg.message_id] if msg and msg.message_id else []
        except Exception as e:
            logger.warning(f"Custom photo send fallback: {e}")

    return await send_three_random_photos_group(target_message)


async def send_start_screen(
    target_message, user, chat_id: int, context: ContextTypes.DEFAULT_TYPE | None = None
) -> None:
    state = load_state()
    em = get_emoji_pack(state)

    safe_name = html.escape(user.first_name or "User")
    mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'
    username = f"@{html.escape(user.username)}" if user.username else "Not set"

    tracked_ids: list[int] = []
    photo_ids = await send_three_random_photos_group(target_message)
    tracked_ids.extend(photo_ids)

    tpl = state.get("we
