"""
Scraper para obtener información de BINs y extras.
"""
from httpx import AsyncClient

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("utils.scraper")

_DEFAULT_BIN = {
    "brand": "N/A",
    "type": "N/A",
    "level": "N/A",
    "bank": "N/A",
    "country_name": "N/A",
    "country_flag": "\U0001F3F4\u200D\u2620\uFE0F",
}


async def get_bin_info(bin_str: str) -> dict:
    """Obtiene información del BIN desde binlist.net API."""
    bin_6 = bin_str[:6]
    async with AsyncClient(follow_redirects=True, timeout=settings.REQUEST_TIMEOUT) as client:
        try:
            response = await client.get(f"https://lookup.binlist.net/{bin_6}")
            if response.status_code == 200:
                data = response.json()
                
                # Extraer scheme (Visa, Mastercard, etc.)
                brand = data.get("scheme", "").upper()
                if not brand:
                    brand = data.get("brand", "N/A").upper()
                
                # Extraer tipo (debit/credit)
                card_type = data.get("type", "N/A").upper()
                
                # Extraer nivel (classic, gold, platinum, etc.)
                level = data.get("brand", "")
                if not level:
                    level = data.get("prepaid", False) and "PREPAID" or "CLASSIC"
                level = level.upper()
                
                # Extraer banco
                bank_data = data.get("bank", {})
                bank = bank_data.get("name", "N/A")
                if bank != "N/A":
                    bank = bank.upper()
                
                # Extraer país
                country_data = data.get("country", {})
                country_name = country_data.get("name", "N/A")
                country_flag = country_data.get("emoji", "\U0001F3F4\u200D\u2620\uFE0F")
                
                logger.info(f"BIN {bin_6} consultado exitosamente desde binlist.net")
                
                return {
                    "brand": brand,
                    "type": card_type,
                    "level": level,
                    "bank": bank,
                    "country_name": country_name,
                    "country_flag": country_flag,
                }
        except Exception as e:
            logger.warning(f"Error al consultar BIN {bin_6} en binlist.net: {e}")

    logger.info(f"Usando datos por defecto para BIN {bin_6}")
    return dict(_DEFAULT_BIN)


async def get_extras(bin_str: str) -> list[str] | None:
    """Obtiene extras (CCs) de un BIN desde API externa."""
    bin_6 = bin_str[:6]
    async with AsyncClient(follow_redirects=True, timeout=settings.REQUEST_TIMEOUT) as client:
        try:
            response = await client.get(
                "https://akatsukichk.com/api/extra/index.php", params={"bin": bin_6}
            )
            if response.status_code != 200:
                return None
            response_json = response.json()
            if not response_json.get("success"):
                return None
            ccs = response_json.get("result", "").split("\n")
            return [cc.strip() for cc in ccs if cc.strip()]
        except Exception as e:
            logger.warning(f"Error al obtener extras para BIN {bin_6}: {e}")
            return None
