
import logging
from typing import Any

from aiogram import html
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    InputMediaPhoto,
)

from config import config

logger = logging.getLogger("StartHelpers")

POSTER_ID = config.RASM_ID
CREATOR_ID = config.CREATOR_ID

SITE_URL = "https://aninov.uz"


def build_start_menu(
    username: str,
    user_id: int,
    user_data: dict | None = None,
):
    """Start menyusi va foydalanuvchi ruxsatlarini tayyorlash."""

    is_privileged = user_id == CREATOR_ID

    if not is_privileged and user_data:
        user_status = str(user_data.get("status", "")).lower()
        is_vip = user_data.get("is_vip", False)

        if is_vip or user_status == "admin":
            is_privileged = True

    should_protect = not is_privileged

    welcome_text = (
        f"👋 Xush kelibsiz, {html.bold(username)}!\n\n"
        f"🎬 {html.bold('AniNovuz')} — siz qidirgan eng sara, "
        "sifatli va sevimli animelar makoniga qadam qo‘ydingiz.\n\n"
        "⚡️ Quyidagi menyudan foydalanib, "
        "darhol tomosha qilishni boshlashingiz mumkin:"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔍 Qidiruv",
                    callback_data="search_menu",
                    style="primary",
                )
            ],
            [
                InlineKeyboardButton(
                    text="👤 Kabinet",
                    callback_data="cabinet",
                    style="primary",
                ),
                InlineKeyboardButton(
                    text="🌐 Sayt",
                    url=SITE_URL,
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📖 Qo'llanma",
                    callback_data="guide",
                    style="success",
                ),
                InlineKeyboardButton(
                    text="💬 Yordam",
                    callback_data="support",
                    style="success",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📢 Reklama",
                    callback_data="advertise",
                    style="primary",
                )
            ],
        ]
    )

    return welcome_text, keyboard, should_protect


async def safe_answer_callback(callback: CallbackQuery):
    """Callback javobini xavfsiz qaytarish."""

    try:
        await callback.answer()
    except TelegramBadRequest as exc:
        logger.debug("Callback answer: %s", exc)
    except Exception:
        logger.exception("Callback answer error")


async def send_text_fallback(
    target: Message,
    welcome_text: str,
    keyboard: InlineKeyboardMarkup,
    should_protect: bool,
):
    """Rasm ishlamasa, menyuni matn ko‘rinishida yuborish."""

    logger.warning(
        "MENU FALLBACK | bot_id=%s | chat_id=%s",
        target.bot.id,
        target.chat.id,
    )

    return await target.answer(
        text=welcome_text,
        reply_markup=keyboard,
        parse_mode="HTML",
        protect_content=should_protect,
    )


async def send_start_photo(
    target: Message,
    welcome_text: str,
    keyboard: InlineKeyboardMarkup,
    should_protect: bool,
):
    """Menyu rasmini yuborish va xatolikni boshqarish."""

    if not POSTER_ID:
        logger.error("MENU IMAGE ERROR: RASM_ID bo‘sh!")
        return await send_text_fallback(
            target,
            welcome_text,
            keyboard,
            should_protect,
        )

    logger.info(
        "MENU IMAGE | bot_id=%s | file_id_length=%s",
        target.bot.id,
        len(POSTER_ID),
    )

    try:
        return await target.answer_photo(
            photo=POSTER_ID,
            caption=welcome_text,
            reply_markup=keyboard,
            parse_mode="HTML",
            protect_content=should_protect,
        )

    except TelegramBadRequest as exc:
        logger.error(
            "MENU PHOTO REJECTED | bot_id=%s | chat_id=%s | error=%s",
            target.bot.id,
            target.chat.id,
            exc,
        )

        return await send_text_fallback(
            target,
            welcome_text,
            keyboard,
            should_protect,
        )

    except Exception:
        logger.exception("MENU PHOTO UNEXPECTED ERROR")

        return await send_text_fallback(
            target,
            welcome_text,
            keyboard,
            should_protect,
        )


async def send_or_edit_start_menu(
    target: Message | CallbackQuery,
    user_id: int,
    username: str,
    session: Any = None,
    user_data: dict = None,
    **kwargs,
):
    """Start menyusini yuborish yoki mavjud menyuni yangilash."""

    welcome_text, keyboard, should_protect = build_start_menu(
        username=username,
        user_id=user_id,
        user_data=user_data,
    )

    # Callback orqali kelgan so‘rov
    if isinstance(target, CallbackQuery):
        message = target.message

        if not isinstance(message, Message):
            await safe_answer_callback(target)
            logger.warning("Callback message mavjud emas.")
            return None

        try:
            if not POSTER_ID:
                raise ValueError("RASM_ID bo‘sh!")

            await message.edit_media(
                media=InputMediaPhoto(
                    media=POSTER_ID,
                    caption=welcome_text,
                    parse_mode="HTML",
                ),
                reply_markup=keyboard,
            )

            await safe_answer_callback(target)
            return message

        except Exception as exc:
            logger.warning(
                "MENU EDIT FAILED | bot_id=%s | error=%s",
                target.bot.id,
                exc,
            )

            # Eski xabarni o‘chirish
            try:
                await message.delete()
            except Exception as delete_exc:
                logger.warning(
                    "MENU DELETE FAILED: %s",
                    delete_exc,
                )

            # Yangi menyuni yuborish
            try:
                result = await send_start_photo(
                    message,
                    welcome_text,
                    keyboard,
                    should_protect,
                )
                await safe_answer_callback(target)
                return result

            except Exception:
                logger.exception("MENU SEND FAILED")

                await safe_answer_callback(target)
                return None

    # Oddiy /start xabari
    elif isinstance(target, Message):

        try:
            await target.delete()
        except Exception:
            pass

        try:
            return await send_start_photo(
                target,
                welcome_text,
                keyboard,
                should_protect,
            )

        except Exception:
            logger.exception("START MENU SEND FAILED")
            return None

    return None
        
