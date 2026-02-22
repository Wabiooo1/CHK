"""
Manager de BIN lookup con triple capa: RAM (CSV) → DB caché → API externa.
"""
from sqlalchemy import select

from app.core.logging import get_logger
from app.database.models import Bin
from app.database.session import async_session
from app.modules.bin_lookup.csv_loader import lookup_bin_ram
from app.utils.scraper import get_bin_info

logger = get_logger("modules.bin_lookup")


async def lookup_bin(bin_str: str) -> dict:
    """
    Busca información de un BIN en 3 capas:
    1. RAM (CSV cargado al inicio) — microsegundos
    2. Caché DB (binlist.net guardados) — milisegundos
    3. API binlist.net — ~1 segundo, guarda en DB
    """
    bin_6 = bin_str[:6]

    # ── CAPA 1: RAM (CSV) ──
    ram_result = lookup_bin_ram(bin_6)
    if ram_result:
        logger.debug(f"BIN {bin_6} encontrado en RAM (CSV)")
        return ram_result

    # ── CAPA 2: Caché DB ──
    async with async_session() as session:
        result = await session.execute(select(Bin).where(Bin.bin_number == bin_6))
        cached = result.scalar_one_or_none()
        if cached:
            logger.debug(f"BIN {bin_6} encontrado en caché DB")
            return {
                "brand": cached.brand or "N/A",
                "type": cached.type or "N/A",
                "level": cached.level or "N/A",
                "bank": cached.bank or "N/A",
                "country_name": cached.country or "N/A",
                "country_flag": cached.country_flag or "\U0001F3F4\u200D\u2620\uFE0F",
            }

    # ── CAPA 3: API binlist.net ──
    info = await get_bin_info(bin_6)

    if info.get("brand", "N/A") != "N/A":
        async with async_session() as session:
            new_bin = Bin(
                bin_number=bin_6,
                brand=info.get("brand"),
                type=info.get("type"),
                level=info.get("level"),
                bank=info.get("bank"),
                country=info.get("country_name"),
                country_flag=info.get("country_flag"),
            )
            session.add(new_bin)
            try:
                await session.commit()
                logger.debug(f"BIN {bin_6} guardado en caché DB")
            except Exception:
                await session.rollback()

    return info
