"""
Servicio de gestión de créditos para CHK PIRATAS.
"""
from datetime import datetime

from sqlalchemy import select

from app.core.config import settings
from app.core.logging import get_logger
from app.database.models import Transaction, User
from app.database.session import async_session

logger = get_logger("services.credits")


async def check_and_deduct(user_id: int, cost: int | None = None) -> tuple[bool, str, int]:
    """
    Verifica si el usuario tiene créditos suficientes y los descuenta.

    Returns:
        (allowed, message, remaining_credits)
    """
    if cost is None:
        cost = settings.CREDITS_PER_CHECK

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return False, "❌ Usuario no encontrado.", 0

        now = datetime.utcnow()

        # VIP con créditos ilimitados
        if settings.VIP_UNLIMITED and user.is_vip and user.vip_until and user.vip_until > now:
            return True, "✅ VIP — sin límite de créditos.", -1

        # Admin siempre tiene acceso
        if user.user_id in settings.ADMIN_IDS:
            return True, "✅ Admin — acceso ilimitado.", -1

        if user.credits < cost:
            return (
                False,
                f"💸 <b>Créditos insuficientes.</b>\n"
                f"Necesitas <code>{cost}</code> crédito(s), tienes <code>{user.credits}</code>.\n"
                f"Usa <code>/buy</code> para obtener más.",
                user.credits,
            )

        # Descontar
        user.credits -= cost
        session.add(Transaction(
            user_id=user_id,
            amount=-cost,
            type="check",
            description=f"Chequeo de tarjeta (-{cost})",
        ))
        await session.commit()
        logger.info(f"Créditos descontados: user={user_id}, cost={cost}, remaining={user.credits}")
        return True, f"✅ Crédito descontado. Restantes: <code>{user.credits}</code>", user.credits


async def add_credits(user_id: int, amount: int, description: str = "Recarga manual") -> tuple[bool, int]:
    """Añade créditos a un usuario."""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return False, 0
        user.credits += amount
        session.add(Transaction(
            user_id=user_id,
            amount=amount,
            type="credit_add",
            description=description,
        ))
        await session.commit()
        logger.info(f"Créditos añadidos: user={user_id}, amount={amount}, total={user.credits}")
        return True, user.credits


async def update_check_stats(user_id: int, is_live: bool) -> None:
    """Actualiza las estadísticas de checks del usuario."""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.total_checks = (user.total_checks or 0) + 1
            if is_live:
                user.live_checks = (user.live_checks or 0) + 1
            else:
                user.dead_checks = (user.dead_checks or 0) + 1
            user.last_check = datetime.utcnow()
            await session.commit()


async def set_user_rank(user_id: int, rank: str) -> bool:
    """Establece el rango de un usuario (user, seller, admin)."""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.rank = rank
            await session.commit()
            return True
    return False


async def set_user_nick(user_id: int, nick: str) -> bool:
    """Establece el nick personalizado de un usuario."""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.nick = nick
            await session.commit()
            return True
    return False


async def set_antispam_limit(user_id: int, limit: int) -> bool:
    """Establece el límite de antispam para un usuario."""
    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.antispam_limit = limit
            await session.commit()
            return True
    return False
