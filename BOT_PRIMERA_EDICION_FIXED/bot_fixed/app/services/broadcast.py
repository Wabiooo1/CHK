
"""
Servicio de broadcast mejorado para enviar mensajes masivos.
"""
import asyncio
import time
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from sqlalchemy import select
from app.core.logging import get_logger
from app.database.models import User
from app.database.session import async_session

logger = get_logger("services.broadcast")

async def broadcast_message(bot: Bot, text: str, admin_id: int, target: str = "all") -> dict:
    """
    Envía un mensaje masivo con segmentación.
    target: "all", "premium", "free"
    Returns:
        dict con estadísticas del envío
    """
    async with async_session() as session:
        query = select(User.user_id)
        if target == "premium":
            query = query.where(User.is_vip == True)
        elif target == "free":
            query = query.where(User.is_vip == False)
        
        result = await session.execute(query)
        user_ids = [row[0] for row in result.all()]

    total = len(user_ids)
    sent = 0
    failed = 0
    blocked = 0
    start_time = time.time()

    logger.info(f"Iniciando broadcast para {total} usuarios (target={target})")

    for uid in user_ids:
        try:
            await bot.send_message(uid, text, parse_mode="HTML")
            sent += 1
        except TelegramForbiddenError:
            blocked += 1
            logger.debug(f"Usuario {uid} bloqueó el bot.")
        except TelegramRetryAfter as e:
            logger.warning(f"Rate limit alcanzado. Esperando {e.retry_after}s")
            await asyncio.sleep(e.retry_after)
            # Reintentar una vez
            try:
                await bot.send_message(uid, text, parse_mode="HTML")
                sent += 1
            except Exception:
                failed += 1
        except Exception as e:
            logger.warning(f"Broadcast fallido para {uid}: {e}")
            failed += 1
        
        # Rate limit preventivo (30 mensajes por segundo es el límite de Telegram para bots)
        await asyncio.sleep(0.05)

    duration = time.time() - start_time
    logger.info(f"Broadcast completado en {duration:.1f}s: {sent} enviados, {blocked} bloqueos, {failed} fallidos")
    
    return {
        "total": total,
        "sent": sent,
        "failed": failed,
        "blocked": blocked,
        "duration": round(duration, 2),
        "target": target
    }
