"""
Middleware de prefijo punto — CHK PIRATAS
Permite usar .comando exactamente igual que /comando
Ej: .st 4111...|12|26|123  →  /st 4111...|12|26|123

Funciona interceptando mensajes que empiezan con '.' y reescribiendo
el texto para que el router de aiogram lo procese como si fuera '/'.
"""
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message

from app.core.logging import get_logger

logger = get_logger("middleware.dot_prefix")

# Todos los comandos que deben soportar el prefijo '.'
DOT_COMMANDS = {
    "chk", "st", "str", "pp", "az", "bt", "sq",
    "nmi", "cko", "od", "adyen", "bcaz", "vbv",
    "gen", "bin", "extra", "fakeid",
    "me", "buy", "claim",
    "scrapper", "ban", "unban",
}


class DotPrefixMiddleware(BaseMiddleware):
    """
    Intercepta mensajes tipo '.st CC|...' y los convierte en '/st CC|...'
    antes de que lleguen al router, para que Command("st") los capture.
    """

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event:   Message,
        data:    Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        text = (event.text or "").strip()

        # Solo actuar si empieza con '.' pero no con '..'
        if not text.startswith(".") or text.startswith(".."):
            return await handler(event, data)

        # Extraer el comando (primera palabra sin el punto)
        parts = text[1:].split(None, 1)   # ej: ["st", "4111...|12|26|123"]
        if not parts:
            return await handler(event, data)

        cmd = parts[0].lower().lstrip("/")

        if cmd not in DOT_COMMANDS:
            return await handler(event, data)

        # Reescribir el texto como /comando args
        rest      = parts[1] if len(parts) > 1 else ""
        new_text  = f"/{cmd} {rest}".strip()

        # Mutar el texto del mensaje para que el router lo vea como /cmd
        event = event.model_copy(update={"text": new_text})
        logger.debug(f"DotPrefix: '{text[:40]}' → '{new_text[:40]}'")

        return await handler(event, data)
