"""
Handlers del Bot Scrapper — CHK PIRATAS

Comandos de inicio por gate (modo checker — solo envía live):
  /scrapperst   → Stripe ST
  /scrapperstr  → Stripe6 (str)
  /scrapperse   → StripeSE
  /scrapperpp   → PayPal
  /scrapperbt   → Braintree
  /scrapperaz   → Authorize.net
  /scrapperbs   → Square
  /scrappernmi  → NMI
  /scrappercko  → Checkout.com
  /scrapperod   → Odoo
  /scrapperadyen→ Adyen
  /scrapperbc   → BigCommerceAZ
  /scrapperiN   → PayPal IN

Comandos de control:
  /scrapper start    → modo libre (sin chequeo, por intervalo)
  /scrapper stop     → detener cualquier modo
  /scrapper status   → ver estado
  /scrapper interval N
  /ban <bin>
  /unban <bin>
"""
import os
from typing import Optional

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from app.core.logging import get_logger
from app.scrapper import engine

logger = get_logger("scrapper.handlers")
router = Router()

# Mapa gate_cmd → nombre legible (para mensajes)
GATE_NAMES = {
    "st":    "Stripe ST",
    "str":   "Stripe6",
    "se":    "StripeSE",
    "pp":    "PayPal",
    "in":    "PayPal IN",
    "bt":    "Braintree",
    "az":    "Authorize.net",
    "sq":    "Square",
    "nmi":   "NMI",
    "cko":   "Checkout.com",
    "od":    "Odoo",
    "adyen": "Adyen",
    "bcaz":  "BigCommerce AZ",
}

# Mapa comando → gate_cmd
CMD_TO_GATE = {
    "scrapperst":   "st",
    "scrapperstr":  "str",
    "scrapperse":   "se",
    "scrapperpp":   "pp",
    "scrapperin":   "in",
    "scrapperbt":   "bt",
    "scrapperaz":   "az",
    "scrapperbs":   "sq",   # bs alias para Square
    "scrappersq":   "sq",
    "scrappernmi":  "nmi",
    "scrappercko":  "cko",
    "scrapperod":   "od",
    "scrapperadyen":"adyen",
    "scrapperbc":   "bcaz",
}


def _admin_ids() -> frozenset:
    raw = os.getenv("ADMIN_IDS", "") or os.getenv("ADMIN_ID", "0")
    return frozenset(
        int(x.strip()) for x in raw.replace(",", " ").split()
        if x.strip().lstrip("-").isdigit()
    ) or frozenset([0])

def _channel_id():
    raw = os.getenv("SCRAPPER_CHANNEL_ID", "").strip()
    if raw.lstrip("-").isdigit():
        return int(raw)
    return raw

def _is_admin(message: Message) -> bool:
    return message.from_user.id in _admin_ids()


# ── Helper: parsear BIN del argumento ─────────────────────────────────────────
def _parse_bin_arg(args_str: str) -> Optional[str]:
    """
    Detecta si el argumento tiene formato BIN (e.g. '525155961360xxxx|06|30' o '453671').
    Devuelve el string normalizado o None si no es válido.
    """
    import re as _re
    if not args_str:
        return None
    raw = args_str.strip()
    parts = raw.split("|")
    full_bin = parts[0].strip()
    if not _re.match(r'^\d{6}', full_bin):
        return None
    # Normalizar año a 4 dígitos
    if len(parts) >= 3:
        month = parts[1].strip()
        year  = parts[2].strip()
        if len(year) == 2 and year.isdigit():
            year = "20" + year
        return f"{full_bin}|{month}|{year}"
    return full_bin   # solo BIN, mes/año aleatorio


# ── Función helper para iniciar en modo checker ───────────────────────────────
async def _start_checker(message: Message, gate_cmd: str, bin_str: Optional[str] = None) -> None:
    if not _is_admin(message):
        return

    channel = _channel_id()
    if not channel:
        await message.answer(
            "❌ <b>SCRAPPER_CHANNEL_ID</b> no configurado en el .env",
            parse_mode="HTML",
        )
        return

    if engine.is_running():
        await message.answer(
            "⚠️ El scrapper ya está corriendo.\n"
            "Usa <code>/scrapper stop</code> primero.",
            parse_mode="HTML",
        )
        return

    gate_name = GATE_NAMES.get(gate_cmd, gate_cmd.upper())
    ok = await engine.start_scrapper(message.bot, channel, gate_cmd=gate_cmd, fixed_bin_str=bin_str)
    if ok:
        stats = engine.get_stats()
        bin_line = f"🎯 BIN fijo  : <code>{bin_str}</code>\n" if bin_str else f"🗂 BINs pool : <b>{stats['total_bins']:,}</b>\n"
        await message.answer(
            f"🚀 <b>Scrapper iniciado — Modo Checker</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🔍 Gate      : <b>{gate_name}</b>\n"
            f"📡 Canal     : <code>{channel}</code>\n"
            f"{bin_line}"
            f"⚡️ Solo envía tarjetas <b>LIVE</b>",
            parse_mode="HTML",
        )
    else:
        await message.answer("⚠️ No se pudo iniciar el scrapper.", parse_mode="HTML")


# ── Comandos de checker por gate ──────────────────────────────────────────────

@router.message(Command("scrapperst"))
async def cmd_scrapperst(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "st", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperstr"))
async def cmd_scrapperstr(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "str", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperse"))
async def cmd_scrapperse(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "se", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperpp"))
async def cmd_scrapperpp(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "pp", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperin"))
async def cmd_scrapperin(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "in", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperbt"))
async def cmd_scrapperbt(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "bt", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperaz"))
async def cmd_scrapperaz(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "az", _parse_bin_arg(command.args or ""))

@router.message(Command("scrappersq"))
async def cmd_scrappersq(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "sq", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperbs"))
async def cmd_scrapperbs(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "sq", _parse_bin_arg(command.args or ""))

@router.message(Command("scrappernmi"))
async def cmd_scrappernmi(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "nmi", _parse_bin_arg(command.args or ""))

@router.message(Command("scrappercko"))
async def cmd_scrappercko(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "cko", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperod"))
async def cmd_scrapperod(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "od", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperadyen"))
async def cmd_scrapperadyen(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "adyen", _parse_bin_arg(command.args or ""))

@router.message(Command("scrapperbc"))
async def cmd_scrapperbc(message: Message, command: CommandObject) -> None:
    await _start_checker(message, "bcaz", _parse_bin_arg(command.args or ""))


# ── /scrapper <sub> ───────────────────────────────────────────────────────────
@router.message(Command("scrapper"))
async def cmd_scrapper(message: Message, command: CommandObject) -> None:
    if not _is_admin(message):
        return

    args = (command.args or "").strip().lower().split()
    sub  = args[0] if args else ""

    if sub == "start":
        channel = _channel_id()
        if not channel:
            await message.answer(
                "❌ <b>SCRAPPER_CHANNEL_ID</b> no configurado en el .env",
                parse_mode="HTML",
            )
            return
        if engine.is_running():
            await message.answer("⚠️ El scrapper ya está corriendo.", parse_mode="HTML")
            return
        ok = await engine.start_scrapper(message.bot, channel, gate_cmd="free")
        if ok:
            stats = engine.get_stats()
            await message.answer(
                f"🚀 <b>Scrapper iniciado — Modo Libre</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"📡 Canal     : <code>{channel}</code>\n"
                f"⏱ Intervalo : <b>{stats['interval']}s</b>\n"
                f"🗂 BINs pool : <b>{stats['total_bins']:,}</b>\n"
                f"📤 Envía todas las tarjetas generadas",
                parse_mode="HTML",
            )
        else:
            await message.answer("⚠️ No se pudo iniciar.", parse_mode="HTML")

    elif "|" in sub or (sub.isdigit() and len(sub) >= 6):
        # Modo: /scrapper 453671|02|2029  →  genera desde BIN fijo, sin checker
        raw_bin = (command.args or "").strip()
        bin_str = _parse_bin_arg(raw_bin)
        if not bin_str:
            await message.answer(
                "❌ Formato inválido.\n"
                "Uso: <code>/scrapper 453671|02|2029</code>  (BIN|mes|año)\n"
                "     <code>/scrapper 453671</code>           (BIN solo, mes/año aleatorio)",
                parse_mode="HTML",
            )
            return
        channel = _channel_id()
        if not channel:
            await message.answer(
                "❌ <b>SCRAPPER_CHANNEL_ID</b> no configurado en el .env",
                parse_mode="HTML",
            )
            return
        if engine.is_running():
            await message.answer(
                "⚠️ El scrapper ya está corriendo.\n"
                "Usa <code>/scrapper stop</code> primero.",
                parse_mode="HTML",
            )
            return
        ok = await engine.start_scrapper(message.bot, channel, gate_cmd="free", fixed_bin_str=bin_str)
        if ok:
            stats = engine.get_stats()
            await message.answer(
                f"🚀 <b>Scrapper iniciado — BIN Fijo</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"🎯 BIN fijo  : <code>{bin_str}</code>\n"
                f"📡 Canal     : <code>{channel}</code>\n"
                f"⏱ Intervalo : <b>{stats['interval']}s</b>\n"
                f"📤 Envía todas las tarjetas generadas (sin chequeo)\n"
                f"💡 Para chequear usa: <code>/scrapperse {bin_str}</code>",
                parse_mode="HTML",
            )
        else:
            await message.answer("⚠️ No se pudo iniciar.", parse_mode="HTML")

    elif sub == "stop":
        ok = await engine.stop_scrapper()
        if ok:
            stats = engine.get_stats()
            mode_label = "Libre" if stats["mode"] == "free" else GATE_NAMES.get(stats["mode"], stats["mode"].upper())
            checked_line = ""
            if stats["mode"] != "free":
                checked_line = f"🔍 Chequeadas : <b>{stats['cards_checked']}</b>\n"
            await message.answer(
                f"🛑 <b>Scrapper detenido</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"🔧 Modo       : <b>{mode_label}</b>\n"
                f"{checked_line}"
                f"📤 Enviadas   : <b>{stats['cards_sent']}</b>\n"
                f"❌ Errores    : <b>{stats['errors']}</b>\n"
                f"⏳ Uptime     : <code>{stats['uptime']}</code>",
                parse_mode="HTML",
            )
        else:
            await message.answer("⚠️ El scrapper no estaba corriendo.", parse_mode="HTML")

    elif sub == "status":
        stats = engine.get_stats()
        icon  = "🟢 ACTIVO" if stats["running"] else "🔴 DETENIDO"
        mode_label = "Libre" if stats["mode"] == "free" else GATE_NAMES.get(stats["mode"], stats["mode"].upper())
        checked_line = ""
        if stats["mode"] != "free":
            checked_line = f"Chequeadas   : <code>{stats['cards_checked']}</code>\n"
        await message.answer(
            f"📊 <b>Estado del Scrapper</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"Estado       : <b>{icon}</b>\n"
            f"Modo         : <b>{mode_label}</b>\n"
            f"Intervalo    : <code>{stats['interval']}s</code> (solo modo libre)\n"
            f"{checked_line}"
            f"Enviadas     : <code>{stats['cards_sent']}</code>\n"
            f"Errores      : <code>{stats['errors']}</code>\n"
            f"BINs total   : <code>{stats['total_bins']:,}</code>\n"
            f"BINs baneados: <code>{stats['banned_bins']}</code>\n"
            f"Uptime       : <code>{stats['uptime']}</code>",
            parse_mode="HTML",
        )

    elif sub == "interval":
        if len(args) < 2 or not args[1].isdigit():
            await message.answer(
                "❌ Uso: <code>/scrapper interval &lt;segundos&gt;</code>\n"
                "Mínimo: <b>5 segundos</b> — Solo aplica en modo libre",
                parse_mode="HTML",
            )
            return
        secs = int(args[1])
        if engine.set_interval(secs):
            note = " (aplica en el próximo ciclo)" if engine.is_running() else ""
            await message.answer(f"✅ Intervalo → <b>{secs}s</b>{note}", parse_mode="HTML")
        else:
            await message.answer("❌ Mínimo 5 segundos.", parse_mode="HTML")

    else:
        gates_list = "\n".join(
            f"<code>/{cmd:18}</code> — {name}"
            for cmd, name in [
                ("scrapperst",    "Stripe ST"),
                ("scrapperstr",   "Stripe6"),
                ("scrapperse",    "StripeSE"),
                ("scrapperpp",    "PayPal"),
                ("scrapperin",    "PayPal IN"),
                ("scrapperbt",    "Braintree"),
                ("scrapperaz",    "Authorize.net"),
                ("scrappersq",    "Square"),
                ("scrappernmi",   "NMI"),
                ("scrappercko",   "Checkout.com"),
                ("scrapperod",    "Odoo"),
                ("scrapperadyen", "Adyen"),
                ("scrapperbc",    "BigCommerce AZ"),
            ]
        )
        await message.answer(
            f"🤖 <b>Scrapper Pirata — Comandos</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"<b>— Modo Libre (por intervalo) —</b>\n"
            f"<code>/scrapper start</code>              — BINs aleatorios, sin chequeo\n"
            f"<code>/scrapper 453671|02|2029</code>     — BIN fijo, sin chequeo\n"
            f"<code>/scrapper stop</code>               — Detener\n"
            f"<code>/scrapper status</code>             — Ver estado\n"
            f"<code>/scrapper interval N</code>         — Cambiar intervalo\n"
            f"\n"
            f"<b>— Modo Checker con BIN fijo (solo LIVE) —</b>\n"
            f"<code>/scrapperse 453671|02|2029</code>   — StripeSE + BIN fijo\n"
            f"<code>/scrapperst 453671|02|2029</code>   — Stripe ST + BIN fijo\n"
            f"<i>También funciona sin BIN → usa pool aleatorio</i>\n"
            f"\n"
            f"<b>— Todos los gates (con o sin BIN fijo) —</b>\n"
            f"{gates_list}\n"
            f"\n"
            f"<b>— Gestión de BINs —</b>\n"
            f"<code>/ban &lt;bin&gt;</code>            — Banear BIN\n"
            f"<code>/unban &lt;bin&gt;</code>          — Desbanear BIN",
            parse_mode="HTML",
        )


# ── /ban y /unban ─────────────────────────────────────────────────────────────
@router.message(Command("ban"))
async def cmd_ban(message: Message, command: CommandObject) -> None:
    if not _is_admin(message):
        return
    bin6 = (command.args or "").strip()[:6]
    if not bin6 or not bin6.isdigit() or len(bin6) != 6:
        await message.answer(
            "❌ Uso: <code>/ban &lt;6 dígitos&gt;</code>",
            parse_mode="HTML",
        )
        return
    if engine.ban_bin(bin6):
        await message.answer(f"🚫 BIN baneado: <code>{bin6}</code>", parse_mode="HTML")
    else:
        await message.answer("❌ BIN inválido.", parse_mode="HTML")


@router.message(Command("unban"))
async def cmd_unban(message: Message, command: CommandObject) -> None:
    if not _is_admin(message):
        return
    bin6 = (command.args or "").strip()[:6]
    if not bin6 or not bin6.isdigit():
        await message.answer(
            "❌ Uso: <code>/unban &lt;6 dígitos&gt;</code>",
            parse_mode="HTML",
        )
        return
    if engine.unban_bin(bin6):
        await message.answer(f"✅ BIN desbaneado: <code>{bin6}</code>", parse_mode="HTML")
    else:
        await message.answer(f"⚠️ El BIN <code>{bin6}</code> no estaba baneado.", parse_mode="HTML")