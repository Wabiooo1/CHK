"""
Handler de Multicheck — CHK PIRATAS
Comando: /ms{gate} — exclusivo VIP/Admin
Permite verificar hasta 5 tarjetas en una sola llamada.

Ejemplos:
  /msst  4111...|12|26|123\n5200...|09|27|456
  /mspp  4111...|12|26|123 5200...|09|27|456
  /msin  ...
"""
import asyncio
import time
from datetime import datetime, timezone

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from app.core.config import settings
from app.core.constants import constants
from app.core.logging import get_logger
from app.database.models import CheckLog, User
from app.database.session import async_session
from app.modules.bin_lookup.manager import lookup_bin
from app.services.credits import add_credits, check_and_deduct, update_check_stats
from app.services.gate_registry import GateRegistry
from app.utils.formatters import format_check_result
from app.utils.parser import parse_cc

logger = get_logger("handlers.multichecker")
router = Router()

_gate_registry: GateRegistry | None = None
MAX_CARDS   = 5
MAX_RETRIES = 2

SEP  = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
SEP2 = "─────────────────────────────────────"


def set_gate_registry(registry: GateRegistry) -> None:
    global _gate_registry
    _gate_registry = registry


async def _is_premium(user_id: int) -> bool:
    """Devuelve True si el usuario es VIP activo o Admin."""
    if user_id in settings.ADMIN_IDS:
        return True
    now = datetime.now(timezone.utc)
    async with async_session() as session:
        u = (await session.execute(select(User).where(User.user_id == user_id))).scalar_one_or_none()
        if not u:
            return False
        return bool(u.is_vip and u.vip_until and u.vip_until > now)


async def _run_gate_with_retry(gate, cc, month, year, cvv):
    """Retry hasta MAX_RETRIES si el resultado es ERROR de red."""
    from app.modules.gates.base import CheckResult
    last = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = await gate.check(cc, month, year, cvv)
        except Exception as e:
            result = CheckResult(
                status="ERROR",
                message=f"{type(e).__name__}: {str(e)[:80]}",
                gate_name=gate.name, response_raw=str(e), cc_bin=cc[:6],
            )
        last = result
        if result.status != "ERROR":
            return result
        if attempt < MAX_RETRIES:
            await asyncio.sleep(1.5)
    return last


def _status_icon(status: str) -> str:
    return {"LIVE": "✅", "DEAD": "❌", "3DS": "🛡️", "ERROR": "⚠️"}.get(status, "❓")


def _parse_multi_cc(text: str, command: str) -> list[dict]:
    """
    Extrae hasta MAX_CARDS tarjetas del texto del mensaje.
    Soporta tarjetas separadas por líneas o espacios.
    """
    # Quitar el comando
    import re
    text = re.sub(r"^[./]\w+\s*", "", text.strip())

    # Separar por saltos de línea primero; si solo hay una línea,
    # intentar separar por patrones de CC (número de 13-19 dígitos)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) == 1:
        # Intentar dividir por múltiples CCs en la misma línea
        import re as _re
        lines = _re.split(r'\s+(?=\d{13,19}[|:/\- ])', lines[0])
        lines = [l.strip() for l in lines if l.strip()]

    cards = []
    for line in lines[:MAX_CARDS]:
        parsed = parse_cc(line)
        if parsed:
            cards.append(parsed)
    return cards


async def _process_multicheck(message: Message, gate_command: str) -> None:
    c       = constants
    user_id = message.from_user.id

    # ── Verificar premium ─────────────────────────────────────────────────
    if not await _is_premium(user_id):
        await message.reply(
            f"🔒 <b>COMANDO VIP</b>\n"
            f"{SEP}\n\n"
            f"⚔️ <code>/ms{gate_command}</code> es exclusivo para tripulantes VIP.\n\n"
            f"💎 Mejora tu membresía con <code>/buy</code>",
            parse_mode="HTML",
        )
        return

    # ── Verificar gate ────────────────────────────────────────────────────
    if not _gate_registry:
        await message.reply(f"{c.CROSS} Sistema de gates no inicializado.", parse_mode="HTML")
        return

    gate = _gate_registry.get(gate_command)
    if not gate:
        cmds = ", ".join(f"<code>/ms{cmd}</code>" for cmd in _gate_registry.commands)
        await message.reply(
            f"{c.CROSS} Gate <code>/ms{gate_command}</code> no disponible.\n"
            f"Gates activos: {cmds}",
            parse_mode="HTML",
        )
        return

    # ── Parsear tarjetas ──────────────────────────────────────────────────
    cards = _parse_multi_cc(message.text, gate_command)
    if not cards:
        await message.reply(
            f"⚠️ <b>FORMATO INVÁLIDO</b>\n"
            f"{SEP2}\n"
            f"Envía hasta {MAX_CARDS} tarjetas, una por línea:\n\n"
            f"<blockquote><code>/ms{gate_command}\n"
            f"4111111111111111|12|26|123\n"
            f"5200000000000007|09|27|456\n"
            f"374251018720955|05|28|1234</code></blockquote>",
            parse_mode="HTML",
        )
        return

    if len(cards) > MAX_CARDS:
        cards = cards[:MAX_CARDS]

    # ── Verificar créditos para TODAS las tarjetas ────────────────────────
    # Admin/VIP ilimitado no necesita créditos reales, pero igual validamos
    total_cost = len(cards) * settings.CREDITS_PER_CHECK
    now_check_allowed, credit_msg, remaining = await check_and_deduct(
        user_id, cost=total_cost
    )
    if not now_check_allowed:
        # Intentar con las que alcancen
        if remaining > 0:
            max_affordable = remaining // settings.CREDITS_PER_CHECK
            if max_affordable == 0:
                await message.reply(credit_msg, parse_mode="HTML")
                return
            cards = cards[:max_affordable]
            # Descontar lo que se puede
            _, credit_msg, remaining = await check_and_deduct(
                user_id, cost=max_affordable * settings.CREDITS_PER_CHECK
            )
        else:
            await message.reply(credit_msg, parse_mode="HTML")
            return

    # ── Mensaje de inicio ─────────────────────────────────────────────────
    header = (
        f"⚔️ <b>MULTICHECK</b> — <code>{gate.name}</code>\n"
        f"{SEP}\n"
        f"💳 {len(cards)} tarjeta(s) en cola\n"
        f"<i>🔥 Iniciando expedición...</i>"
    )
    status_msg = await message.reply(header, parse_mode="HTML")

    results_summary = []

    # ── Procesar cada tarjeta secuencialmente ─────────────────────────────
    for idx, card in enumerate(cards, start=1):
        bin_preview = card["cc"][:6]

        # Actualizar estado del progreso
        progress_lines = "\n".join(
            f"   {_status_icon(r['status'])} <code>{r['bin']}...</code> {r['status']} — {r['msg'][:50]}"
            for r in results_summary
        )
        pending = "\n".join(
            f"   ⏳ <code>{c2['cc'][:6]}...</code>"
            for c2 in cards[idx-1:]
        )

        try:
            await status_msg.edit_text(
                f"⚔️ <b>MULTICHECK</b> — <code>{gate.name}</code>\n"
                f"{SEP}\n"
                f"🔄 Procesando {idx}/{len(cards)}: <code>{bin_preview}xxxxxx</code>\n"
                f"{SEP2}\n"
                f"{progress_lines}\n"
                f"{pending}",
                parse_mode="HTML",
            )
        except Exception:
            pass

        # Lookup BIN
        bin_info = await lookup_bin(card["bin"])

        # Ejecutar gate
        start_t = time.time()
        result  = await _run_gate_with_retry(
            gate, card["cc"], card["month"], card["year"], card["cvv"]
        )
        elapsed = time.time() - start_t

        # Reembolso si ERROR (solo usuarios no-admin)
        if result.status == "ERROR" and remaining not in (-1, None):
            refunded, new_bal = await add_credits(
                user_id, settings.CREDITS_PER_CHECK, "Reembolso multicheck ERROR"
            )
            if refunded:
                remaining = new_bal

        # Actualizar estadísticas
        if result.status != "ERROR":
            await update_check_stats(user_id, result.is_live)

        # Guardar log
        async with async_session() as session:
            session.add(CheckLog(
                user_id=user_id,
                gate=gate.name,
                cc_bin=card["bin"],
                status=result.status,
                response=result.message[:200],
            ))
            await session.commit()

        results_summary.append({
            "status":  result.status,
            "bin":     card["bin"],
            "full":    card["full"],
            "msg":     result.message,
            "elapsed": elapsed,
            "result":  result,
            "bin_info": bin_info,
            "card":    card,
        })

        # Enviar resultado individual como mensaje separado
        check_number = None
        async with async_session() as session:
            u = (await session.execute(select(User).where(User.user_id == user_id))).scalar_one_or_none()
            if u:
                check_number = u.total_checks

        formatted = format_check_result(
            result, card["full"], bin_info, elapsed,
            remaining_credits=remaining if remaining != -1 else None,
            check_number=check_number,
            username=message.from_user.username,
            user_id=user_id,
            db_user=u,
        )
        await message.reply(formatted, parse_mode="HTML")

        # Pequeña pausa entre tarjetas para no saturar el gate
        if idx < len(cards):
            # Invalidar sesión entre tarjetas para que cada una use sesión limpia
            try:
                from app.modules.gates.stripe_gates.stripe_session import invalidate_session
                invalidate_session()
            except Exception:
                pass
            await asyncio.sleep(3.5)

    # ── Resumen final ──────────────────────────────────────────────────────
    lives  = sum(1 for r in results_summary if r["status"] == "LIVE")
    deads  = sum(1 for r in results_summary if r["status"] == "DEAD")
    tds    = sum(1 for r in results_summary if r["status"] == "3DS")
    errors = sum(1 for r in results_summary if r["status"] == "ERROR")
    total  = len(results_summary)

    summary_lines = "\n".join(
        f"   {_status_icon(r['status'])} <code>{r['full']}</code>"
        for r in results_summary
    )

    # Obtener nick para el resumen
    async with async_session() as session:
        u = (await session.execute(select(User).where(User.user_id == user_id))).scalar_one_or_none()
        user_label = u.nick if u and u.nick != "¿?" else (message.from_user.username or user_id)

    final_msg = (
        f"📊 <b>RESUMEN MULTICHECK</b>\n"
        f"{SEP}\n"
        f"⚔️ Gate: <code>{gate.name}</code>  ·  Total: {total}\n"
        f"{SEP2}\n"
        f"{summary_lines}\n"
        f"{SEP2}\n"
        f"✅ Lives: <b>{lives}</b>  ❌ Deads: <b>{deads}</b>  "
        f"🛡️ 3DS: <b>{tds}</b>  ⚠️ Errors: <b>{errors}</b>\n"
        f"{SEP}\n"
        f"👤 <b>{user_label}</b>  ·  ☠️ <b>CHK PIRATAS</b>"
    )

    try:
        await status_msg.edit_text(final_msg, parse_mode="HTML")
    except Exception:
        await message.reply(final_msg, parse_mode="HTML")

    logger.info(
        f"Multicheck: user={user_id} gate={gate.name} "
        f"cards={total} lives={lives} deads={deads}"
    )


# ── Registro dinámico de /ms{gate} ────────────────────────────────────────────

def _make_ms_handler(cmd: str):
    async def handler(message: Message) -> None:
        await _process_multicheck(message, cmd)
    handler.__name__ = f"ms_{cmd}"
    return handler


_MS_GATE_COMMANDS = ["st", "str", "se", "pp", "in", "az", "bt", "sq", "nmi", "cko", "od", "adyen", "bcaz", "chk", "sp", "shopify", "shop", "vbv"]

for _cmd in _MS_GATE_COMMANDS:
    router.message(Command(f"ms{_cmd}"))(_make_ms_handler(_cmd))
