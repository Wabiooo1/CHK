"""
CHK PIRATAS — Bot de Telegram
Punto de entrada principal.
Corre ambos bots: CHK Principal + Scrapper Pirata.
"""
import asyncio
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy import select
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.constants import constants
from app.core.logging import setup_logging, get_logger
from app.database.models import User
from app.database.session import async_session, init_db

# Handlers bot principal
from app.bot.handlers import admin, user, checker, tools, vip, callbacks, multichecker

# Middlewares
from app.bot.middlewares.antispam import AntiSpamMiddleware

# Keyboards
from app.bot.keyboards.inline_kb import get_main_keyboard

# Services
from app.services.gate_registry import create_registry

# BIN CSV loader
from app.modules.bin_lookup.csv_loader import load_bins_csv, total_bins

# Scrapper
from app.scrapper.handlers import scrapper_cmds

logger = get_logger("main")


# ════════════════════════════════════════════════════
# BOT PRINCIPAL — CHK PIRATAS
# ════════════════════════════════════════════════════

async def cmd_start(message: Message, command: CommandObject | None = None) -> None:
    """Comando /start — Bienvenida + sistema de referidos."""
    c = constants
    user_id = message.from_user.id
    now = datetime.utcnow()

    referrer_id = None
    if command and command.args:
        arg = command.args.strip()
        if arg.startswith("ref_"):
            try:
                referrer_id = int(arg[4:])
                if referrer_id == user_id:
                    referrer_id = None
            except ValueError:
                referrer_id = None

    if referrer_id:
        async with async_session() as session:
            result = await session.execute(select(User).where(User.user_id == user_id))
            existing = result.scalar_one_or_none()
            if not existing:
                ref_result = await session.execute(select(User).where(User.user_id == referrer_id))
                referrer = ref_result.scalar_one_or_none()
                if referrer:
                    referrer.credits = (referrer.credits or 0) + settings.REFERRAL_CREDITS
                    referrer.referral_count = (referrer.referral_count or 0) + 1
                    logger.info(
                        f"Referido: user={user_id} referido por {referrer_id}, "
                        f"+{settings.REFERRAL_CREDITS} creditos al referidor"
                    )
                    try:
                        await message.bot.send_message(
                            referrer_id,
                            f"🎉 <b>¡Nuevo referido!</b>\n"
                            f"@{message.from_user.username or 'Alguien'} se unio usando tu enlace.\n"
                            f"💰 <b>+{settings.REFERRAL_CREDITS} creditos</b> anadidos a tu cuenta.",
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass
                    await session.commit()

    try:
        await message.answer_photo(
            photo=c.IMG_WELCOME,
            caption=c.WELCOME_MSG,
            parse_mode="HTML",
            reply_markup=get_main_keyboard(),
        )
    except Exception:
        await message.answer(c.WELCOME_MSG, parse_mode="HTML", reply_markup=get_main_keyboard())


async def cmd_cmds(message: Message) -> None:
    await message.answer(constants.HELP_MSG, parse_mode="HTML")


async def run_main_bot() -> None:
    """Arranca el bot principal CHK PIRATAS."""
    registry = create_registry()
    checker.set_gate_registry(registry)
    multichecker.set_gate_registry(registry)

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    # DotPrefix PRIMERO: convierte .cmd → /cmd antes de que llegue al antispam
    from app.bot.middlewares.dot_prefix import DotPrefixMiddleware
    dp.message.middleware(DotPrefixMiddleware())
    dp.message.middleware(AntiSpamMiddleware(
        default_cooldown=settings.DEFAULT_COOLDOWN,
        admin_id=settings.ADMIN_ID,
        admin_ids=settings.ADMIN_IDS,
    ))
    dp.message.register(cmd_start, Command("start"))
    dp.message.register(cmd_cmds, Command("cmds", "help"))
    dp.include_router(admin.router)
    dp.include_router(user.router)
    dp.include_router(checker.router)
    dp.include_router(multichecker.router)
    dp.include_router(tools.router)
    dp.include_router(vip.router)
    dp.include_router(callbacks.router)

    logger.info(f"Bot Principal iniciado | Admin IDs: {sorted(settings.ADMIN_IDS)}")
    logger.info(f"Gates activos: {registry.commands}")
    if total_bins() > 0:
        logger.info(f"BINs en RAM: {total_bins():,}")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot Principal detenido.")


# ════════════════════════════════════════════════════
# BOT SCRAPPER — PIRATA SCRAPPER
# ════════════════════════════════════════════════════

async def run_scrapper_bot() -> None:
    """Arranca el bot scrapper."""
    scrapper_token = os.getenv("SCRAPPER_BOT_TOKEN", "").strip()
    if not scrapper_token:
        logger.warning("SCRAPPER_BOT_TOKEN no configurado — Bot Scrapper deshabilitado.")
        return

    bot = Bot(
        token=scrapper_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(scrapper_cmds.router)

    logger.info("Bot Scrapper iniciado | Esperando comandos del admin...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot Scrapper detenido.")


# ════════════════════════════════════════════════════
# MAIN — Arranca ambos bots en paralelo
# ════════════════════════════════════════════════════

async def main() -> None:
    setup_logging()
    logger.info("=" * 55)
    logger.info("  CHK PIRATAS — Sistema dual de bots")
    logger.info("=" * 55)

    logger.info("Inicializando base de datos...")
    await init_db()
    logger.info("Base de datos lista.")

    csv_path = os.getenv("BINS_CSV_PATH", "data/bins.csv")
    if os.path.exists(csv_path):
        logger.info(f"Cargando BINs desde CSV: {csv_path}")
        count = load_bins_csv(csv_path)
        logger.info(f"BINs cargados en RAM: {count:,}")
    else:
        logger.warning(f"CSV de BINs no encontrado en '{csv_path}'.")

    # Carga de proxies (antes de arrancar los bots)
    from app.services.proxy_manager import proxy_manager
    proxy_path = os.path.join("data", "proxies.txt")
    if os.path.exists(proxy_path):
        logger.info("Cargando proxies desde proxies.txt...")
        count = await asyncio.to_thread(proxy_manager.load)
        stats = proxy_manager.stats()
        logger.info(
            f"Proxies listos: {count} activos "
            f"(autenticados={stats['auth']}, ip:port={stats['no_auth']}, rechazados={stats['dead']})"
        )
    else:
        logger.warning("data/proxies.txt no encontrado — gates correrán sin proxy.")

    logger.info("Lanzando bots en paralelo...")
    await asyncio.gather(
        run_main_bot(),
        run_scrapper_bot(),
        return_exceptions=True,
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Sistema detenido por el usuario.")
        sys.exit(0)
