"""
Handler de comandos de administración — CHK PIRATAS.
"""
import uuid
from datetime import datetime, timedelta

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import func, select

from app.core.config import settings
from app.core.constants import constants
from app.core.logging import get_logger
from app.database.models import CheckLog, Key, User
from app.database.session import async_session
from app.services.broadcast import broadcast_message
from app.services.credits import add_credits

logger = get_logger("handlers.admin")

router = Router()

# Planes predefinidos: nombre → créditos
CREDIT_PLANS = {
    "PLAN-100":  100,
    "PLAN-250":  250,
    "PLAN-500":  500,
    "PLAN-1000": 1000,
    "PLAN-5000": 5000,
}


def _is_admin(user_id: int) -> bool:
    return user_id in settings.ADMIN_IDS


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} <b>ACCESO DENEGADO</b> {c.LOCK}", parse_mode="HTML")
        return

    text = (
        f"{c.CROWN} <b>PANEL DEL ALMIRANTE</b> {c.TROPHY}\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"{c.CHART} <b>ESTADÍSTICAS</b>\n"
        f"   • <code>/stats</code> — Ver estadísticas generales\n\n"
        f"{c.CROWN} <b>GESTIÓN VIP</b>\n"
        f"   • <code>/addvip &lt;id&gt; [días]</code> — Otorgar VIP\n"
        f"   • <code>/genkey &lt;días&gt; [cantidad]</code> — Generar keys VIP\n\n"
        f"{c.COIN} <b>PLANES DE CRÉDITOS</b>\n"
        f"   • <code>/genplan &lt;PLAN-100|250|500|1000|5000&gt; [cant]</code>\n"
        f"   • <code>/addcredits &lt;id&gt; &lt;cant&gt;</code> — Dar créditos\n\n"
        f"{c.TOOLS} <b>CONFIGURACIÓN</b>\n"
        f"   • <code>/set_antispam &lt;id&gt; &lt;seg&gt;</code>\n"
        f"   • <code>/rank &lt;id&gt; &lt;rango&gt;</code>\n"
        f"   • <code>/info &lt;id&gt;</code> — Info de usuario\n\n"
        f"{c.SKULL} <b>MODERACIÓN</b>\n"
        f"   • <code>/ban &lt;id&gt;</code> — Banear usuario\n"
        f"   • <code>/unban &lt;id&gt;</code> — Desbanear usuario\n\n"
        f"{c.MEGAPHONE} <b>COMUNICACIÓN</b>\n"
        f"   • <code>/broadcast &lt;msg&gt;</code> — Mensaje masivo\n\n"
        f"{c.LINE_DOUBLE}\n"
        f"<i>{c.PIRATE_FLAG} El Almirante tiene el control total {c.PIRATE_FLAG}</i>"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    async with async_session() as session:
        total_users  = (await session.execute(select(func.count(User.id)))).scalar() or 0
        vip_users    = (await session.execute(select(func.count(User.id)).where(User.is_vip == True))).scalar() or 0
        banned_users = (await session.execute(select(func.count(User.id)).where(User.is_banned == True))).scalar() or 0
        total_checks = (await session.execute(select(func.count(CheckLog.id)))).scalar() or 0
        live_checks  = (await session.execute(
            select(func.count(CheckLog.id)).where(CheckLog.status.in_(["LIVE","APPROVED","AUTORIZADA","CHARGED"]))
        )).scalar() or 0
        dead_checks  = (await session.execute(select(func.count(CheckLog.id)).where(CheckLog.status == "DEAD"))).scalar() or 0
        total_keys   = (await session.execute(select(func.count(Key.id)))).scalar() or 0
        used_keys    = (await session.execute(select(func.count(Key.id)).where(Key.is_used == True))).scalar() or 0

    pct = f"{(live_checks/total_checks*100):.1f}%" if total_checks > 0 else "0%"

    text = (
        f"{c.CHART} <b>ESTADÍSTICAS DEL NAVÍO</b> {c.TROPHY}\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"{c.PERSON} <b>USUARIOS</b>\n"
        f"{c.LINE_THIN}\n"
        f"   • Total: <code>{total_users}</code>\n"
        f"   • VIPs: <code>{vip_users}</code> {c.CROWN}\n"
        f"   • Baneados: <code>{banned_users}</code> 🚫\n\n"
        f"{c.SWORD} <b>VERIFICACIONES</b>\n"
        f"{c.LINE_THIN}\n"
        f"   • Total: <code>{total_checks}</code>\n"
        f"   • {c.CHECK} Lives: <code>{live_checks}</code>\n"
        f"   • {c.CROSS} Deads: <code>{dead_checks}</code>\n"
        f"   • Tasa: <code>{pct}</code>\n\n"
        f"{c.KEY} <b>KEYS VIP</b>\n"
        f"{c.LINE_THIN}\n"
        f"   • Total: <code>{total_keys}</code>\n"
        f"   • Canjeadas: <code>{used_keys}</code>\n"
        f"   • Disponibles: <code>{total_keys - used_keys}</code>\n\n"
        f"{c.LINE_DOUBLE}\n"
        f"<i>{c.PIRATE_FLAG} CHK PIRATAS — Dashboard del Almirante {c.PIRATE_FLAG}</i>"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("addvip"))
async def cmd_addvip(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 2:
        await message.reply(f"{c.WARN} Uso: <code>/addvip &lt;user_id&gt; [días]</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
        days = int(parts[2]) if len(parts) > 2 else 30
    except ValueError:
        await message.reply(f"{c.CROSS} ID y días deben ser números.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")
            return
        now = datetime.utcnow()
        if user.is_vip and user.vip_until and user.vip_until > now:
            user.vip_until = user.vip_until + timedelta(days=days)
        else:
            user.is_vip = True
            user.vip_until = now + timedelta(days=days)
        await session.commit()
        vip_until = user.vip_until

    await message.reply(
        f"{c.CROWN} VIP otorgado a <code>{target_id}</code> por <b>{days} días</b>.\n"
        f"Expira: <code>{vip_until.strftime('%d/%m/%Y %H:%M')}</code>",
        parse_mode="HTML",
    )


@router.message(Command("addcredits"))
async def cmd_addcredits(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/addcredits &lt;user_id&gt; &lt;cantidad&gt;</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
        amount = int(parts[2])
    except ValueError:
        await message.reply(f"{c.CROSS} ID y cantidad deben ser números.", parse_mode="HTML")
        return

    success, new_total = await add_credits(target_id, amount, f"Admin: +{amount} créditos")
    if success:
        await message.reply(
            f"{c.COIN} <b>{amount}</b> créditos añadidos a <code>{target_id}</code>.\n"
            f"Total actual: <code>{new_total}</code>",
            parse_mode="HTML",
        )
    else:
        await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")


@router.message(Command("setcooldown"))
async def cmd_setcooldown(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/setcooldown &lt;user_id&gt; &lt;segundos&gt;</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
        seconds = int(parts[2])
    except ValueError:
        await message.reply(f"{c.CROSS} ID y segundos deben ser números.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")
            return
        user.cooldown_seconds = seconds
        await session.commit()

    await message.reply(
        f"{c.CLOCK} Cooldown de <code>{target_id}</code> cambiado a <b>{seconds}s</b>.",
        parse_mode="HTML",
    )


@router.message(Command("genkey"))
async def cmd_genkey(message: Message) -> None:
    """Genera N keys VIP. Uso: /genkey <días> [cantidad]"""
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    days = 30
    quantity = 1

    if len(parts) > 1:
        try:
            days = int(parts[1])
        except ValueError:
            pass
    if len(parts) > 2:
        try:
            quantity = max(1, min(int(parts[2]), 50))  # máximo 50 de una vez
        except ValueError:
            pass

    generated = []
    async with async_session() as session:
        for _ in range(quantity):
            key_string = f"PIRATA-{uuid.uuid4().hex[:8].upper()}-{uuid.uuid4().hex[:4].upper()}"
            session.add(Key(
                key_string=key_string,
                duration_days=days,
                key_type="vip",
            ))
            generated.append(key_string)
        await session.commit()

    keys_text = "\n".join(f"<code>{k}</code>" for k in generated)
    await message.reply(
        f"{c.KEY} <b>Keys VIP Generadas</b> {c.KEY}\n"
        f"{c.LINE_DOUBLE}\n"
        f"📅 Duración: <b>{days} días</b> · Cantidad: <b>{quantity}</b>\n"
        f"{c.LINE_THIN}\n\n"
        f"{keys_text}\n\n"
        f"{c.LINE_DOUBLE}",
        parse_mode="HTML",
    )
    logger.info(f"Admin: {quantity} key(s) VIP generadas ({days} días)")


@router.message(Command("genplan"))
async def cmd_genplan(message: Message) -> None:
    """
    J. Genera keys de plan de créditos.
    Uso: /genplan <PLAN-100|250|500|1000|5000> [cantidad]
    """
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 2:
        planes_text = "\n".join(f"   • <code>{k}</code> → {v} créditos" for k, v in CREDIT_PLANS.items())
        await message.reply(
            f"{c.COIN} <b>Planes disponibles:</b>\n\n{planes_text}\n\n"
            f"Uso: <code>/genplan PLAN-500 [cantidad]</code>",
            parse_mode="HTML",
        )
        return

    plan_name = parts[1].upper()
    if plan_name not in CREDIT_PLANS:
        available = ", ".join(f"<code>{k}</code>" for k in CREDIT_PLANS)
        await message.reply(
            f"{c.CROSS} Plan <code>{plan_name}</code> no existe.\n"
            f"Disponibles: {available}",
            parse_mode="HTML",
        )
        return

    quantity = 1
    if len(parts) > 2:
        try:
            quantity = max(1, min(int(parts[2]), 50))
        except ValueError:
            pass

    credits_amount = CREDIT_PLANS[plan_name]
    generated = []
    async with async_session() as session:
        for _ in range(quantity):
            key_string = f"{plan_name}-{uuid.uuid4().hex[:8].upper()}"
            session.add(Key(
                key_string=key_string,
                duration_days=0,          # Sin duración VIP
                credits_amount=credits_amount,
                key_type="credits",
                plan_name=plan_name,
            ))
            generated.append(key_string)
        await session.commit()

    keys_text = "\n".join(f"<code>{k}</code>" for k in generated)
    await message.reply(
        f"{c.COIN} <b>Keys de Plan Generadas</b>\n"
        f"{c.LINE_DOUBLE}\n"
        f"💼 Plan: <b>{plan_name}</b> · {credits_amount} créditos · Cantidad: <b>{quantity}</b>\n"
        f"{c.LINE_THIN}\n\n"
        f"{keys_text}\n\n"
        f"{c.LINE_DOUBLE}",
        parse_mode="HTML",
    )
    logger.info(f"Admin: {quantity} key(s) de {plan_name} ({credits_amount} créditos) generadas")


@router.message(Command("ban"))
async def cmd_ban(message: Message) -> None:
    """M. Banear usuario."""
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 2:
        await message.reply(f"{c.WARN} Uso: <code>/ban &lt;user_id&gt;</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        await message.reply(f"{c.CROSS} ID debe ser un número.", parse_mode="HTML")
        return

    if target_id in settings.ADMIN_IDS:
        await message.reply(f"{c.CROSS} No puedes banearte a ti mismo, Almirante.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")
            return
        if user.is_banned:
            await message.reply(f"{c.WARN} Usuario <code>{target_id}</code> ya está baneado.", parse_mode="HTML")
            return
        user.is_banned = True
        await session.commit()

    await message.reply(
        f"🚫 <b>Usuario baneado</b>\n"
        f"ID: <code>{target_id}</code>\n"
        f"Usa <code>/unban {target_id}</code> para revertir.",
        parse_mode="HTML",
    )
    logger.info(f"Admin: usuario {target_id} baneado")


@router.message(Command("unban"))
async def cmd_unban(message: Message) -> None:
    """M. Desbanear usuario."""
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 2:
        await message.reply(f"{c.WARN} Uso: <code>/unban &lt;user_id&gt;</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        await message.reply(f"{c.CROSS} ID debe ser un número.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")
            return
        if not user.is_banned:
            await message.reply(f"{c.WARN} Usuario <code>{target_id}</code> no está baneado.", parse_mode="HTML")
            return
        user.is_banned = False
        await session.commit()

    await message.reply(
        f"{c.CHECK} <b>Usuario desbaneado</b>\n"
        f"ID: <code>{target_id}</code>",
        parse_mode="HTML",
    )
    logger.info(f"Admin: usuario {target_id} desbaneado")


@router.message(Command("rank"))
async def cmd_rank(message: Message) -> None:
    """Cambia el rango de un usuario."""
    c = constants
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.strip().split()
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/rank &lt;user_id&gt; &lt;user|seller|admin&gt;</code>", parse_mode="HTML")
        return
    try:
        target_id = int(parts[1])
        new_rank = parts[2].lower()
        if new_rank not in ["user", "seller", "admin"]:
            raise ValueError
    except ValueError:
        await message.reply(f"{c.CROSS} Datos inválidos.", parse_mode="HTML")
        return
    from app.services.credits import set_user_rank
    if await set_user_rank(target_id, new_rank):
        await message.reply(f"{c.CHECK} Rango de <code>{target_id}</code> actualizado a <b>{new_rank.upper()}</b>.", parse_mode="HTML")
    else:
        await message.reply(f"{c.CROSS} Usuario no encontrado.", parse_mode="HTML")


@router.message(Command("set_antispam"))
async def cmd_set_antispam(message: Message) -> None:
    """Configura el antispam de un usuario."""
    c = constants
    if not _is_admin(message.from_user.id):
        return

    parts = message.text.split()
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/set_antispam ID SEGUNDOS</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
        seconds = int(parts[2])
    except ValueError:
        await message.reply(f"{c.CROSS} IDs y segundos deben ser números.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.reply(f"{c.CROSS} Usuario no encontrado.", parse_mode="HTML")
            return
        
        user.cooldown_seconds = seconds
        await session.commit()

    await message.reply(f"{c.CHECK} Antispam de <code>{target_id}</code> actualizado a <b>{seconds}s</b>.", parse_mode="HTML")


@router.message(Command("nick"))
async def cmd_nick(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.strip().split(maxsplit=2)
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/nick &lt;user_id&gt; &lt;nuevo_nick&gt;</code>", parse_mode="HTML")
        return
    try:
        target_id = int(parts[1])
        new_nick = parts[2]
    except ValueError:
        await message.reply(f"{c.CROSS} ID debe ser un número.", parse_mode="HTML")
        return
    from app.services.credits import set_user_nick
    if await set_user_nick(target_id, new_nick):
        await message.reply(f"{c.CHECK} Nick de <code>{target_id}</code> actualizado a <b>{new_nick}</b>.", parse_mode="HTML")
    else:
        await message.reply(f"{c.CROSS} Usuario no encontrado.", parse_mode="HTML")


@router.message(Command("antispam"))
async def cmd_antispam(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.strip().split()
    if len(parts) < 3:
        await message.reply(f"{c.WARN} Uso: <code>/antispam &lt;user_id&gt; &lt;segundos&gt;</code>", parse_mode="HTML")
        return
    try:
        target_id = int(parts[1])
        limit = int(parts[2])
    except ValueError:
        await message.reply(f"{c.CROSS} Datos inválidos.", parse_mode="HTML")
        return
    from app.services.credits import set_antispam_limit
    if await set_antispam_limit(target_id, limit):
        await message.reply(f"{c.CHECK} Antispam de <code>{target_id}</code> actualizado a <b>{limit}s</b>.", parse_mode="HTML")
    else:
        await message.reply(f"{c.CROSS} Usuario no encontrado.", parse_mode="HTML")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message) -> None:
    """Envía un mensaje masivo con segmentación."""
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.split(maxsplit=2)
    target = "all"
    raw_text = ""

    if len(parts) < 2:
        await message.reply(
            f"{c.WARN} <b>Uso:</b> <code>/broadcast [target] &lt;mensaje&gt;</code>\n"
            f"Targets: <code>all</code>, <code>premium</code>, <code>free</code>",
            parse_mode="HTML"
        )
        return

    if parts[1].lower() in ["all", "premium", "free"]:
        target = parts[1].lower()
        if len(parts) < 3:
            await message.reply(f"{c.WARN} Debes incluir un mensaje.", parse_mode="HTML")
            return
        raw_text = parts[2]
    else:
        raw_text = message.text.replace("/broadcast", "", 1).strip()

    broadcast_text = (
        f"{c.MEGAPHONE} <b>Mensaje del Almirante</b> {c.MEGAPHONE}\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"{raw_text}\n\n"
        f"{c.LINE_DOUBLE}\n"
        f"{c.PIRATE_FLAG} <b>CHK PIRATAS</b>"
    )

    status_msg = await message.reply(f"{c.CLOCK} Iniciando broadcast ({target})...", parse_mode="HTML")
    
    stats = await broadcast_message(message.bot, broadcast_text, message.from_user.id, target=target)
    
    await status_msg.edit_text(
        f"{c.CHECK} <b>Broadcast completado</b>\n"
        f"{c.LINE_DOUBLE}\n"
        f"🎯 Target: <code>{stats['target']}</code>\n"
        f"✅ Enviados: <code>{stats['sent']}</code>\n"
        f"🚫 Bloqueos: <code>{stats['blocked']}</code>\n"
        f"❌ Fallidos: <code>{stats['failed']}</code>\n"
        f"⏱️ Duración: <code>{stats['duration']}s</code>",
        parse_mode="HTML"
    )


@router.message(Command("info"))
async def cmd_info(message: Message) -> None:
    c = constants
    if not _is_admin(message.from_user.id):
        await message.reply(f"{c.CROSS} Acceso denegado.", parse_mode="HTML")
        return

    parts = message.text.strip().split()
    if len(parts) < 2:
        await message.reply(f"{c.WARN} Uso: <code>/info &lt;user_id&gt;</code>", parse_mode="HTML")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        await message.reply(f"{c.CROSS} ID debe ser un número.", parse_mode="HTML")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == target_id))
        user = result.scalar_one_or_none()

    if not user:
        await message.reply(f"{c.CROSS} Usuario <code>{target_id}</code> no encontrado.", parse_mode="HTML")
        return

    now = datetime.utcnow()
    is_vip = user.is_vip and user.vip_until and user.vip_until > now
    ban_str = " 🚫 <b>BANEADO</b>" if user.is_banned else ""

    text = (
        f"{c.INFO} <b>Info de Usuario</b>{ban_str}\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"🆔 <b>ID:</b> <code>{user.user_id}</code>\n"
        f"📝 <b>Username:</b> @{user.username or 'N/A'}\n"
        f"🎖️ <b>VIP:</b> {'✅ Sí' if is_vip else '❌ No'}\n"
        f"{c.COIN} <b>Créditos:</b> <code>{user.credits}</code>\n"
        f"🔗 <b>Referido por:</b> <code>{user.referred_by or 'N/A'}</code>\n"
        f"{c.CHART} <b>Checks:</b> <code>{user.total_checks or 0}</code> "
        f"({c.CHECK} {user.live_checks or 0} / {c.CROSS} {user.dead_checks or 0})\n"
        f"{c.CLOCK} <b>Cooldown:</b> <code>{user.cooldown_seconds or 3}s</code>\n"
        f"📅 <b>Registro:</b> <code>{user.joined_at.strftime('%d/%m/%Y') if user.joined_at else 'N/A'}</code>\n"
        f"{c.LINE_DOUBLE}"
    )
    await message.reply(text, parse_mode="HTML")


# ── /proxies ─────────────────────────────────────────────────────────────────
@router.message(Command("proxies"))
async def cmd_proxies(message: Message) -> None:
    """Gestión de proxies — solo admin."""
    if message.from_user.id not in settings.ADMIN_IDS:
        return

    from app.services.proxy_manager import proxy_manager
    stats = proxy_manager.stats()

    if not proxy_manager.is_loaded:
        await message.answer(
            "⚠️ <b>Proxies no cargados</b>\n"
            "Asegúrate de que existe <code>data/proxies.txt</code> y reinicia el bot,\n"
            "o usa <code>/proxies reload</code> para cargarlos en caliente.",
            parse_mode="HTML",
        )
        return

    await message.answer(
        f"🔌 <b>Estado de Proxies</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Total cargados : <code>{stats['total']}</code>\n"
        f"✅ Activos      : <code>{stats['active']}</code>\n"
        f"❌ Muertos      : <code>{stats['dead']}</code>\n"
        f"🔐 Autenticados : <code>{stats['auth']}</code>\n"
        f"🌐 ip:port      : <code>{stats['no_auth']}</code>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Usa <code>/proxies reload</code> para recargar el archivo.",
        parse_mode="HTML",
    )


@router.message(Command("proxies_reload"))
async def cmd_proxies_reload(message: Message) -> None:
    """Recarga proxies.txt en caliente — solo admin."""
    if message.from_user.id not in settings.ADMIN_IDS:
        return

    await message.answer("🔄 Recargando proxies...", parse_mode="HTML")

    from app.services.proxy_manager import proxy_manager
    import asyncio
    count = await asyncio.to_thread(proxy_manager.reload)

    stats = proxy_manager.stats()
    await message.answer(
        f"✅ <b>Proxies recargados</b>\n"
        f"Válidos: <b>{count}</b> "
        f"(auth={stats['auth']}, ip:port={stats['no_auth']})\n"
        f"Muertos/rechazados: <b>{stats['dead']}</b>",
        parse_mode="HTML",
    )
