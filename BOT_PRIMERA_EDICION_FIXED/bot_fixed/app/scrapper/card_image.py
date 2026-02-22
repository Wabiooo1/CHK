"""
Generador de imagen de tarjeta — CHK PIRATAS Scrapper
Devuelve el PNG de fondo limpio, sin datos superpuestos.
Los datos de la tarjeta van en el caption del mensaje de Telegram.
"""
import io
import os
from typing import Optional

from app.core.logging import get_logger

logger = get_logger("scrapper.card_image")

BG_PATH = os.path.join("data", "assets", "card_bg.png")


def generate_card_image() -> Optional[bytes]:
    """
    Retorna el PNG del fondo de tarjeta en bytes, sin modificaciones.
    """
    try:
        from PIL import Image
    except ImportError as e:
        logger.error(f"Pillow no instalado: {e}")
        return None

    try:
        if not os.path.exists(BG_PATH):
            logger.error(f"Imagen base no encontrada: {BG_PATH}")
            return None

        img = Image.open(BG_PATH).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        buf.seek(0)
        return buf.read()

    except Exception as e:
        logger.error(f"Error cargando imagen de tarjeta: {e}", exc_info=True)
        return None
