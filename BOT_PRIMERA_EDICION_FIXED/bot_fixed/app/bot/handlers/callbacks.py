"""
Handler de callbacks inline — CHK PIRATAS.
UI renovada con todos los gates y referral screen.
"""
from datetime import datetime

from aiogram import Router
from aiogram.types import CallbackQuery
from sqlalchemy import select

from app.core.constants import constants
from app.database.models import User
from app.database.session import async_session
from app.bot.keyboards.inline_kb import (
    get_main_keyboard, get_gates_keyboard, get_tools_keyboard,
    get_vip_keyboard, get_back_keyboard, get_profile_keyboard,
    get_gate_detail_keyboard,
)

router = Router()

SEP  = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
SEP2 = "─────────────────────────────────────"


async def _send(callback: CallbackQuery, text: str, markup, photo_url: str = None):
    try:
        await callback.message.delete()
    except Exception:
        pass
    if photo_url:
        try:
            await callback.message.answer_photo(
                photo=photo_url, caption=text,
                parse_mode="HTML", reply_markup=markup,
            )
            return
        except Exception:
            pass
    await callback.message.answer(text, parse_mode="HTML", reply_markup=markup)


# ── INICIO ────────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "start")
async def cb_start(callback: CallbackQuery) -> None:
    c = constants
    await _send(callback, c.WELCOME_MSG, get_main_keyboard(), photo_url=c.IMG_WELCOME)
    await callback.answer()


# ── AYUDA ─────────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "help")
async def cb_help(callback: CallbackQuery) -> None:
    await _send(callback, constants.HELP_MSG, get_back_keyboard())
    await callback.answer()


# ── VIP ───────────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "buy")
async def cb_buy(callback: CallbackQuery) -> None:
    c = constants
    await _send(callback, c.BUY_MSG, get_vip_keyboard(), photo_url=c.IMG_VIP)
    await callback.answer()


@router.callback_query(lambda c: c.data == "vip_claim")
async def cb_vip_claim(callback: CallbackQuery) -> None:
    c = constants
    text = (
        f"🔑 <b>CANJEAR KEY</b>\n"
        f"{SEP}\n\n"
        f"<b>Key VIP:</b>\n"
        f"<blockquote><code>/claim PIRATA-XXXX-XXXX</code></blockquote>\n\n"
        f"<b>Key de créditos:</b>\n"
        f"<blockquote><code>/claim PLAN-500-XXXXXXXX</code></blockquote>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_vip_keyboard())
    await callback.answer()


# ── GATES ─────────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "gates")
async def cb_gates(callback: CallbackQuery) -> None:
    text = (
        f"⚔️ <b>GATES DISPONIBLES</b>\n"
        f"{SEP}\n\n"
        f"⚡ <b>Stripe</b>      <code>/st</code>\n"
        f"🅿️ <b>PayPal 3$</b>      <code>/in</code>\n"
        f"🅿️ <b>PayPal 25$</b>      <code>/pp</code>\n"
        f"🟣 <b>Adyen</b>       <code>/adyen</code>\n"
        f"🛒 <b>BigCommerce</b> <code>/bcaz</code>\n"
        f"🔵 <b>Stripe 6$</b>   <code>/str</code>\n"
        f"🏪 <b>Odoo</b>        <code>/od</code>\n\n"
        f"{SEP2}\n"
        f"<i>Toca un gate para ver detalles y uso</i>"
    )
    await _send(callback, text, get_gates_keyboard())
    await callback.answer()


# Detalle de cada gate
_GATE_INFO = {
    "gate_stripe": {
        "title": "⚡ STRIPE GATE",
        "desc":  "WooCommerce",
        "cmd":   "st",
        "time":  "~8-15s",
        "note":  "Requiere login — sesión reutilizada",
    },
    "gate_paypal": {
        "title": "🅿️ PAYPAL GATE",
        "desc":  "Gate de paypal",
        "cmd":   "pp",
        "time":  "~3-6s",
        "note":  "Token extraído dinámicamente",
    },
    "gate_adyen": {
        "title": "🟣 ADYEN GATE",
        "desc":  "ADYEN + Magento",
        "cmd":   "adyen",
        "time":  "~4-8s",
        "note":  "Hyva Checkout · todo dinámico",
    },
    "gate_bcaz": {
        "title": "🛒 BIGCOMMERCE + AZ GATE",
        "desc":  "BigCommerce",
        "cmd":   "bcaz",
        "time":  "~5-10s",
        "note":  "Authorize.Net embebido",
    },
    "gate_stripe6": {
        "title": "🔵 STRIPE 6$ GATE",
        "desc":  "Stripe WooCommerce  $6 charge",
        "cmd":   "str",
        "time":  "~8-15s",
        "note":  "Cargo real de $6",
    },
    "gate_odoo": {
        "title": "🏪 ODOO GATE",
        "desc":  "Odoo eCommerce · EU",
        "cmd":   "od",
        "time":  "~4-8s",
        "note":  "Stripe embebido en Odoo",
    },
}


@router.callback_query(lambda c: c.data.startswith("gate_") and c.data != "gate_help")
async def cb_gate_detail(callback: CallbackQuery) -> None:
    info = _GATE_INFO.get(callback.data)
    if not info:
        await callback.answer("Gate no disponible", show_alert=True)
        return

    text = (
        f"{info['title']}\n"
        f"{SEP}\n\n"
        f"🌐 {info['desc']}\n"
        f"⏱ Tiempo: {info['time']}\n"
        f"💡 {info['note']}\n\n"
        f"{SEP2}\n"
        f"<b>Uso:</b>\n"
        f"<blockquote><code>/{info['cmd']} CC|MM|AA|CVV</code></blockquote>\n"
        f"<b>Ejemplo:</b>\n"
        f"<code>/{info['cmd']} 4532015112830366|12|26|123</code>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_gate_detail_keyboard(info['cmd']))
    await callback.answer()


@router.callback_query(lambda c: c.data == "gate_help")
async def cb_gate_help(callback: CallbackQuery) -> None:
    text = (
        f"❓ <b>CÓMO USAR LOS GATES</b>\n"
        f"{SEP}\n\n"
        f"<b>Formato:</b>\n"
        f"<blockquote><code>/[gate] CC|MM|AA|CVV</code></blockquote>\n\n"
        f"<b>Ejemplo real:</b>\n"
        f"<code>/st 4532015112830366|12|26|123</code>\n\n"
        f"{SEP2}\n"
        f"• <b>CC:</b>  13-19 dígitos\n"
        f"• <b>MM:</b>  01-12\n"
        f"• <b>AA:</b>  2 o 4 dígitos\n"
        f"• <b>CVV:</b> 3-4 dígitos\n"
        f"• Separador: <code>|</code>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_gates_keyboard())
    await callback.answer()


# ── HERRAMIENTAS ──────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "tools")
async def cb_tools(callback: CallbackQuery) -> None:
    text = (
        f"🛠 <b>HERRAMIENTAS</b>\n"
        f"{SEP}\n\n"
        f"🔥 <b>Generar CC</b>  <code>/gen &lt;bin&gt; [cant]</code>\n"
        f"   Tarjetas válidas con algoritmo Luhn\n\n"
        f"🔍 <b>BIN Lookup</b>  <code>/bin &lt;bin&gt;</code>\n"
        f"   Banco · País · Tipo · Nivel\n\n"
        f"💳 <b>Extras</b>      <code>/extra &lt;bin&gt;</code>\n"
        f"   CCs adicionales por BIN\n\n"
        f"🪪 <b>Fake ID</b>     <code>/fakeid</code>\n"
        f"   Identidad completa · Nombre · Dir · SSN · IP\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_tools_keyboard())
    await callback.answer()


@router.callback_query(lambda c: c.data == "tool_gen")
async def cb_tool_gen(callback: CallbackQuery) -> None:
    text = (
        f"🔥 <b>GENERADOR DE TARJETAS</b>\n"
        f"{SEP}\n\n"
        f"<b>Uso:</b>\n"
        f"<blockquote><code>/gen &lt;bin&gt; [cantidad]</code></blockquote>\n\n"
        f"<b>Ejemplos:</b>\n"
        f"<code>/gen 441111</code>        · 10 CCs\n"
        f"<code>/gen 441111 20</code>     · 20 CCs\n"
        f"<code>/gen 441111|12|26 5</code> · mes/año fijo\n\n"
        f"Máximo: <b>50</b> por generación\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_tools_keyboard())
    await callback.answer()


@router.callback_query(lambda c: c.data == "tool_bin")
async def cb_tool_bin(callback: CallbackQuery) -> None:
    text = (
        f"🔍 <b>BIN LOOKUP</b>\n"
        f"{SEP}\n\n"
        f"Banco · País · Tipo · Nivel\n"
        f"Base local ({0:,} BINs) + binlist.net\n\n"
        f"<b>Uso:</b>\n"
        f"<blockquote><code>/bin 453201</code></blockquote>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_tools_keyboard())
    await callback.answer()


@router.callback_query(lambda c: c.data == "tool_extra")
async def cb_tool_extra(callback: CallbackQuery) -> None:
    text = (
        f"💳 <b>EXTRAS POR BIN</b>\n"
        f"{SEP}\n\n"
        f"CCs adicionales desde fuentes externas.\n\n"
        f"<b>Uso:</b>\n"
        f"<blockquote><code>/extra 453201</code></blockquote>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_tools_keyboard())
    await callback.answer()


@router.callback_query(lambda c: c.data == "tool_fakeid")
async def cb_tool_fakeid(callback: CallbackQuery) -> None:
    text = (
        f"🪪 <b>FAKE ID</b>\n"
        f"{SEP}\n\n"
        f"Genera una identidad ficticia completa:\n"
        f"nombre · dirección · email · SSN · IP · user-agent\n\n"
        f"<b>Uso:</b>\n"
        f"<blockquote><code>/fakeid</code></blockquote>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_tools_keyboard())
    await callback.answer()


# ── PERFIL ────────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "profile")
async def cb_profile(callback: CallbackQuery) -> None:
    from app.core.config import settings as cfg
    c       = constants
    user_id = callback.from_user.id

    async with async_session() as session:
        result = await session.execute(select(User).where(User.user_id == user_id))
        user   = result.scalar_one_or_none()

    if not user:
        await _send(callback, f"{c.CROSS} No estás registrado. Usa <code>/start</code>.", get_back_keyboard())
        await callback.answer()
        return

    now    = datetime.utcnow()
    is_vip = user.is_vip and user.vip_until and user.vip_until > now
    total  = user.total_checks or 0
    lives  = user.live_checks  or 0
    pct    = f"{(lives/total*100):.1f}%" if total > 0 else "0.0%"

    rank       = f"👑 VIP PREMIUM"  if is_vip else "⚓ Free Member"
    cred_str   = "♾️ Ilimitados"    if is_vip and cfg.VIP_UNLIMITED else str(user.credits or 0)
    cooldown   = "0s (VIP)"         if is_vip else f"{user.cooldown_seconds or 3}s"

    vip_line = ""
    if is_vip and user.vip_until:
        remaining = (user.vip_until - now).days
        vip_line  = f"\n⏳ VIP expira: <code>{user.vip_until.strftime('%d/%m/%Y')}</code> ({remaining}d)"

    me = await callback.bot.get_me()
    bot_username = me.username or "el_bot"
    ref_link     = f"https://t.me/{bot_username}?start=ref_{user_id}"

    text = (
        f"👤 <b>MI PERFIL</b>\n"
        f"{SEP}\n\n"
        f"🆔 <code>{user.user_id}</code>  ·  @{user.username or 'N/A'}\n"
        f"🎖️ {rank}{vip_line}\n\n"
        f"{SEP2}\n"
        f"💰 Créditos:  <code>{cred_str}</code>\n"
        f"📊 Checks:    <code>{total}</code>  ·  ✅ <code>{lives}</code>  ({pct})\n"
        f"⏱ Cooldown:  <code>{cooldown}</code>\n\n"
        f"{SEP2}\n"
        f"🔗 <code>{ref_link}</code>\n\n"
        f"{SEP}\n"
        f"<i>Usa <code>/me</code> para el perfil completo</i>"
    )
    await _send(callback, text, get_profile_keyboard())
    await callback.answer()


# ── REFERIDOS ─────────────────────────────────────────────────────────────────
@router.callback_query(lambda c: c.data == "referral")
async def cb_referral(callback: CallbackQuery) -> None:
    from app.core.config import settings as cfg
    user_id      = callback.from_user.id
    me = await callback.bot.get_me()
    bot_username = me.username or "el_bot"
    ref_link     = f"https://t.me/{bot_username}?start=ref_{user_id}"

    text = (
        f"🔗 <b>PROGRAMA DE REFERIDOS</b>\n"
        f"{SEP}\n\n"
        f"Comparte tu enlace y gana créditos\n"
        f"por cada nuevo usuario que se una:\n\n"
        f"<b>Tu enlace:</b>\n"
        f"<blockquote><code>{ref_link}</code></blockquote>\n\n"
        f"🎁 <b>Recompensa:</b> <code>+{cfg.REFERRAL_CREDITS}</code> créditos por referido\n\n"
        f"{SEP2}\n"
        f"<i>El crédito se acredita cuando tu referido\n"
        f"usa /start por primera vez</i>\n\n"
        f"{SEP}"
    )
    await _send(callback, text, get_back_keyboard())
    await callback.answer()
