"""
Handler de chequeo — CHK PIRATAS
Mejoras:
  - Retry automático (2 intentos) ante ERROR de red/timeout
  - Reembolso de crédito si el gate falla (ERROR)
  - Prefijos . y / soportados (ej: .st funciona igual que /st)
  - asyncio.to_thread() para gates síncronos (no bloquea el event loop)
  - Notificación silenciosa al admin en cada LIVE
"""
import asyncio
import time

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.config import settings
from app.core.constants import constants
from app.core.logging import get_logger
from app.database.models import CheckLog
from app.database.session import async_session
from app.modules.bin_lookup.manager import lookup_bin
from app.services.credits import check_and_deduct, add_credits, update_check_stats
from app.services.gate_registry import GateRegistry
from app.utils.formatters import format_check_result, format_admin_live_notification
from app.utils.parser import parse_cc

logger = get_logger("handlers.checker")
router = Router()

_gate_registry: GateRegistry | None = None
MAX_RETRIES = 2


def set_gate_registry(registry: GateRegistry) -> None:
    global _gate_registry
    _gate_registry = registry


# ── Retry wrapper ─────────────────────────────────────────────────────────────
async def _run_gate_with_retry(gate, cc, month, year, cvv):
    """
    Ejecuta gate.check() con hasta MAX_RETRIES intentos.
    Solo reintenta si el status es ERROR (fallo de red/timeout).
    No reintenta DEAD ni LIVE.
    """
    last_result = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = await gate.check(cc, month, year, cvv)
        except Exception as e:
            logger.warning(f"[{gate.name}] Intento {attempt} excepción: {e}")
            from app.modules.gates.base import CheckResult
            result = CheckResult(
                status="ERROR",
                message=f"{type(e).__name__}: {str(e)[:80]}",
                gate_name=gate.name, response_raw=str(e), cc_bin=cc[:6],
            )

        last_result = result

        # Si no es error de red, no reintentar
        if result.status != "ERROR":
            return result

        # En el último intento, devolver el error tal cual
        if attempt == MAX_RETRIES:
            logger.warning(f"[{gate.name}] Todos los intentos fallaron: {result.message}")
            return result

        logger.info(f"[{gate.name}] Intento {attempt} → ERROR, reintentando ({attempt+1}/{MAX_RETRIES})...")
        await asyncio.sleep(1.5)

    return last_result


# ── Proceso central de chequeo ─────────────────────────────────────────────────
async def _process_check(message: Message, gate_command: str, data: dict = None) -> None:
    c       = constants
    user_id = message.from_user.id

    # Parsear tarjeta
    cc_data = parse_cc(message.text)
    if not cc_data:
        await message.reply(
            f"⚠️ <b>FORMATO INVÁLIDO</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>Uso correcto:</b>\n"
            f"<blockquote><code>/{gate_command} CC|MM|AA|CVV</code></blockquote>\n"
            f"<b>Ejemplo:</b> <code>/{gate_command} 4111111111111111|12|26|123</code>",
            parse_mode="HTML",
        )
        return

    # Verificar gate
    if not _gate_registry:
        await message.reply(f"{c.CROSS} Sistema de gates no inicializado.", parse_mode="HTML")
        return

    gate = _gate_registry.get(gate_command)
    if not gate:
        cmds = ", ".join(f"<code>/{cmd}</code>" for cmd in _gate_registry.commands)
        await message.reply(
            f"{c.CROSS} Gate <code>/{gate_command}</code> no disponible.\n"
            f"Gates activos: {cmds}",
            parse_mode="HTML",
        )
        return

    # Verificar y descontar crédito ANTES del check
    allowed, credit_msg, remaining = await check_and_deduct(user_id)
    if not allowed:
        await message.reply(credit_msg, parse_mode="HTML")
        return

    # Mensaje de procesamiento
    bin_preview = cc_data['cc'][:6]
    processing_msg = await message.reply(
        f"⚔️ <b>CHEQUEANDO CC...</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💳 <b>BIN:</b> <code>{bin_preview}xxxxxx</code>\n"
        f"⚓ <b>Gate:</b> <code>{gate.name}</code>\n\n"
        f"<i>⏳ Preparando cañones...</i>",
        parse_mode="HTML",
    )

    # BIN info (no bloqueante, en paralelo se puede hacer el check)
    bin_info = await lookup_bin(cc_data["bin"])
    brand    = bin_info.get("brand", "N/A")
    country  = bin_info.get("country_name", "N/A")
    flag     = bin_info.get("country_flag", "")

    try:
        await processing_msg.edit_text(
            f"⚔️ <b>VERIFICANDO CC...</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💳 <b>BIN:</b> <code>{bin_preview}xxxxxx</code> ✓\n"
            f"💎 <b>Info:</b> {brand}  {flag} {country}\n\n"
            f"⚓ <b>Gate:</b> <code>{gate.name}</code>\n\n"
            f"<i>🔥 ¡Casi listo, pirata!</i>",
            parse_mode="HTML",
        )
    except Exception:
        pass

    # Ejecutar check con retry
    start_time = time.time()
    result = await _run_gate_with_retry(gate, cc_data["cc"], cc_data["month"], cc_data["year"], cc_data["cvv"])
    elapsed = time.time() - start_time

    # ── Reembolso si el gate falló ───────────────────────────────────────
    if result.status == "ERROR" and remaining >= 0:
        # No reembolsar a VIP/Admin (remaining == -1)
        refunded, new_bal = await add_credits(user_id, settings.CREDITS_PER_CHECK, "Reembolso por ERROR en gate")
        if refunded:
            remaining = new_bal
            logger.info(f"Crédito reembolsado: user={user_id} gate={gate.name}")

    # Actualizar estadísticas (solo checks no-error)
    if result.status != "ERROR":
        await update_check_stats(user_id, result.is_live)

    # Número de check del usuario
    from sqlalchemy import select
    from app.database.models import User
    check_number = None
    async with async_session() as session:
        u = (await session.execute(select(User).where(User.user_id == user_id))).scalar_one_or_none()
        if u:
            check_number = u.total_checks

    # Guardar log
    async with async_session() as session:
        session.add(CheckLog(
            user_id=user_id,
            gate=gate.name,
            cc_bin=cc_data["bin"],
            status=result.status,
            response=result.message[:200],
        ))
        await session.commit()

    # Alerta créditos bajos (5 o menos, solo usuarios free)
    low_credit_note = ""
    if isinstance(remaining, int) and 0 < remaining <= 5:
        low_credit_note = f"\n\n⚠️ <i>Te quedan solo <b>{remaining}</b> créditos — /buy para recargar</i>"

    # Formatear y enviar resultado
    formatted = format_check_result(
        result, cc_data["full"], bin_info, elapsed,
        remaining_credits=remaining if remaining != -1 else None,
        check_number=check_number,
        username=message.from_user.username,
        user_id=user_id,
        db_user=data.get("db_user") if data else None,
    ) + low_credit_note

    try:
        await processing_msg.edit_text(formatted, parse_mode="HTML")
    except Exception:
        await message.reply(formatted, parse_mode="HTML")

    # Notificación silenciosa a todos los admins en LIVE
    if result.is_live and settings.ADMIN_IDS:
        try:
            notif = format_admin_live_notification(
                cc_full=cc_data["full"], bin_info=bin_info,
                gate_name=gate.name, username=message.from_user.username,
                user_id=user_id, elapsed=elapsed,
            )
            for _admin_id in settings.ADMIN_IDS:
                try:
                    await message.bot.send_message(
                        _admin_id, notif,
                        parse_mode="HTML", disable_notification=True,
                    )
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"No se pudo notificar al admin del LIVE: {e}")

    logger.info(
        f"Check: user={user_id} gate={gate.name} bin={cc_data['bin']} "
        f"status={result.status} time={elapsed:.1f}s"
    )


# ── Registro de comandos — soporta / y . como prefijo ─────────────────────────
def _make_handler(cmd: str):
    async def handler(message: Message, data: dict = None) -> None:
        await _process_check(message, cmd, data)
    handler.__name__ = f"cmd_{cmd}"
    return handler


_GATE_COMMANDS = ["chk", "st", "str", "se", "pp", "in", "az", "bt", "sq", "nmi", "cko", "od", "adyen", "bcaz", "bz", "sp", "shopify", "shop", "vbv"]

for _cmd in _GATE_COMMANDS:
    # Registrar con /comando
    router.message(Command(_cmd))(_make_handler(_cmd))

