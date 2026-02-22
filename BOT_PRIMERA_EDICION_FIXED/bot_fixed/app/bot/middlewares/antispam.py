
import math
from datetime import datetime, timedelta
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message
from sqlalchemy import select
from app.core.config import settings
from app.core.logging import get_logger
from app.database.models import Chat, User
from app.database.session import async_session

logger = get_logger("middleware.antispam")

# Lista de comandos que activan el antispam (gates)
GATE_COMMANDS = [
    "st", "str", "se", "pp", "in", "adyen", "bcaz", "bz", "sp", "shopify", "shop", "vbv", "chk", "od",
    "msst", "msstr", "msse", "mspp", "msin", "msadyen", "msbcaz", "msbz", "mssp", "msshopify", "msshop", "msvbv", "mschk", "msod"
]

class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, default_cooldown: int = 30, admin_id: int = 0, admin_ids: frozenset = None) -> None:
        super().__init__()
        self.default_cooldown = max(0, default_cooldown)
        self.admin_id = admin_id
        self.admin_ids = admin_ids or (frozenset([admin_id]) if admin_id else frozenset())

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any],
    ) -> Any:
        # Usar el evento mutado por middlewares anteriores (como DotPrefix)
        message = data.get("event", event)
        if not isinstance(message, Message) or not message.from_user:
            return await handler(event, data)

        user_id = message.from_user.id
        now = datetime.utcnow()

        async with async_session() as session:
            user_result = await session.execute(select(User).where(User.user_id == user_id))
            user = user_result.scalar_one_or_none()

            if not user:
                expire_at = now + timedelta(hours=settings.FREE_CREDITS_EXPIRE_HOURS)
                user = User(
                    user_id=user_id,
                    username=message.from_user.username,
                    credits=settings.INITIAL_CREDITS,
                    cooldown_seconds=self.default_cooldown,
                    joined_at=now,
                    free_credits_expire_at=expire_at,
                )
                session.add(user)
                logger.info(f"Nuevo usuario: {user_id} (@{message.from_user.username})")
            else:
                if message.from_user.username and message.from_user.username != user.username:
                    user.username = message.from_user.username
                if user.cooldown_seconds is None:
                    user.cooldown_seconds = self.default_cooldown

            # M. Verificar ban
            if user.is_banned:
                await session.commit()
                return await event.answer(
                    "🚫 <b>Has sido baneado del bot.</b>\n"
                    "Contacta al soporte si crees que es un error.",
                    parse_mode="HTML",
                )

            # L. Expiración de créditos gratuitos
            is_vip_active = user.is_vip and user.vip_until and user.vip_until > now
            if (
                user.free_credits_expire_at
                and now > user.free_credits_expire_at
                and user.credits > 0
                and not is_vip_active
                and user.user_id not in self.admin_ids
            ):
                expired_credits = user.credits
                user.credits = 0
                user.free_credits_expire_at = None
                logger.info(f"Créditos expirados: user={user_id}, cantidad={expired_credits}")

            # Registrar chat
            if message.chat:
                chat_result = await session.execute(select(Chat).where(Chat.chat_id == message.chat.id))
                chat = chat_result.scalar_one_or_none()
                chat_title = getattr(message.chat, "title", None)
                if not chat:
                    chat = Chat(
                        chat_id=message.chat.id,
                        chat_type=str(message.chat.type),
                        title=chat_title,
                        last_seen_at=now,
                    )
                    session.add(chat)
                else:
                    chat.chat_type = str(message.chat.type)
                    chat.title = chat_title or chat.title
                    chat.last_seen_at = now

            # Cooldown — SOLO PARA GATES
            is_gate_command = False
            text = (message.text or "").strip()
            if text.startswith("/"):
                cmd = text.split()[0][1:].lower()
                if cmd in GATE_COMMANDS:
                    is_gate_command = True

            if is_gate_command:
                cooldown = max(0, int(user.cooldown_seconds or self.default_cooldown))
                if is_vip_active:
                    cooldown = 0
                
                if user.last_check and user_id not in self.admin_ids and cooldown > 0:
                    elapsed = (now - user.last_check).total_seconds()
                    if elapsed < cooldown:
                        await session.commit()
                        wait_seconds = math.ceil(cooldown - elapsed)
                        return await message.answer(
                            f"⏳ <b>Calma, pirata.</b> Espera <code>{wait_seconds}s</code> antes del siguiente check.",
                            parse_mode="HTML",
                        )

            await session.commit()

        data["db_user"] = user
        return await handler(event, data)
