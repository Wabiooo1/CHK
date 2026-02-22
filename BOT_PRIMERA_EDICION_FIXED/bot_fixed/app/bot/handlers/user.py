
"""
Handler de comandos de usuario — CHK PIRATAS.
"""
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from app.core.config import settings
from app.core.constants import constants
from app.database.models import User
from app.database.session import async_session
from app.bot.keyboards.inline_kb import get_main_keyboard

router = Router()

def _progress_bar(current, total, length=10):
    if total <= 0: return "░" * length
    filled = int(length * current // total)
    return "█" * filled + "░" * (length - filled)

@router.message(Command("me", "profile"))
async def cmd_me(message: Message, db_user: User = None) -> None:
    c = constants
    user_id = message.from_user.id
    
    if not db_user:
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id == user_id))
            db_user = result.scalar_one_or_none()
    
    if not db_user:
        await message.reply(f"{c.CROSS} No estás registrado. Usa <code>/start</code>.", parse_mode="HTML")
        return

    user = db_user
    now = datetime.utcnow()
    is_vip = user.is_vip and user.vip_until and user.vip_until > now
    
    total = user.total_checks or 0
    lives = user.live_checks or 0
    pct = (lives / total * 100) if total > 0 else 0
    progress = _progress_bar(pct, 100)
    
    rank_name = (user.rank or "user").upper()
    role_icon = "👑" if rank_name == "ADMIN" else ("🎖" if rank_name == "SELLER" else "⚓")
    
    # FIX: Obtener username del bot con get_me() para evitar AttributeError en aiogram v3
    me = await message.bot.get_me()
    bot_username = me.username or "el_bot"
    ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"

    text = (
        f"{c.PIRATE_FLAG} <b>TU PERFIL PIRATA</b> {c.PIRATE_FLAG}\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"👤 <b>Nick:</b> <code>{user.nick or '¿?'}</code>\n"
        f"🆔 <b>ID:</b> <code>{user.user_id}</code>\n"
        f"🎖 <b>Rango:</b> <code>{rank_name}</code> {role_icon}\n"
        f"💰 <b>Créditos:</b> <code>{user.credits}</code>\n\n"
        f"{c.CHART} <b>ESTADÍSTICAS</b>\n"
        f"   ┌─ <b>Checks:</b> <code>{total}</code>\n"
        f"   ├─ <b>Lives:</b>  <code>{lives}</code>\n"
        f"   └─ <b>Tasa:</b>   <code>{pct:.1f}%</code>\n"
        f"   <code>{progress}</code>\n\n"
        f"🔗 <b>REFERIDOS:</b> <code>{user.referral_count or 0}</code>\n"
        f"<blockquote><code>{ref_link}</code></blockquote>\n\n"
        f"{c.LINE_DOUBLE}"
    )
    await message.reply(text, parse_mode="HTML")

@router.message(Command("nick"))
async def cmd_nick(message: Message) -> None:
    c = constants
    parts = message.text.split(None, 1)
    if len(parts) < 2:
        await message.reply(f"{c.WARN} Uso: <code>/nick &lt;nuevo_nombre&gt;</code>", parse_mode="HTML")
        return
    
    new_nick = parts[1][:15].strip()
    user_id = message.from_user.id
    
    from app.services.credits import set_user_nick
    if await set_user_nick(user_id, new_nick):
        await message.reply(f"{c.CHECK} Tu nick ha sido actualizado a: <b>{new_nick}</b>", parse_mode="HTML")
    else:
        await message.reply(f"{c.CROSS} Error al actualizar nick.", parse_mode="HTML")
