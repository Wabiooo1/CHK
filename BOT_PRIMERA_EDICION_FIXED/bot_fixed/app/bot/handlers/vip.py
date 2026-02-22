"""
Handler de comandos VIP — CHK PIRATAS.
"""
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from app.core.constants import constants
from app.database.models import User
from app.database.session import async_session

router = Router()


@router.message(Command("vipstatus"))
async def cmd_vipstatus(message: Message) -> None:
    """Muestra el estado VIP del usuario."""
    c = constants
    user_id = message.from_user.id

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()

    if not user:
        await message.reply(f"{c.CROSS} No estás registrado.", parse_mode="HTML")
        return

    now = datetime.utcnow()
    if user.is_vip and user.vip_until and user.vip_until > now:
        remaining = user.vip_until - now
        days = remaining.days
        hours = remaining.seconds // 3600

        text = (
            f"{c.CROWN} <b>Estado VIP</b> {c.CROWN}\n"
            f"{c.LINE}\n\n"
            f"{c.CHECK} <b>VIP Activo</b>\n\n"
            f"📅 <b>Expira:</b> <code>{user.vip_until.strftime('%d/%m/%Y %H:%M')}</code>\n"
            f"{c.CLOCK} <b>Restante:</b> <code>{days}d {hours}h</code>\n\n"
            f"{c.STAR} <b>Beneficios activos:</b>\n"
            f"  {c.CHECK} Checks ilimitados\n"
            f"  {c.CHECK} Cooldown reducido\n"
            f"  {c.CHECK} Todos los gates\n"
            f"{c.LINE}"
        )
    else:
        text = (
            f"{c.ANCHOR} <b>Estado VIP</b>\n"
            f"{c.LINE}\n\n"
            f"{c.CROSS} <b>No tienes VIP activo.</b>\n\n"
            f"Usa <code>/buy</code> para obtener VIP\n"
            f"O canjea una key: <code>/claim &lt;key&gt;</code>\n"
            f"{c.LINE}"
        )

    await message.reply(text, parse_mode="HTML")
