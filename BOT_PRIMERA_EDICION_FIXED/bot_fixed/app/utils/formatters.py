"""
Formateadores de mensajes — CHK PIRATAS
Diseño renovado: limpio, legible, sin ruido visual.
"""
import re

from app.core.constants import constants
from app.modules.gates.base import CheckResult

SEP  = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
SEP2 = "─────────────────────────────────────"

# Dominios internos que nunca deben aparecer en mensajes al usuario
_HIDDEN_PATTERNS = [
    r'https?://[^\s<>"\']+',          # cualquier URL
    r'www\.[a-z0-9\-]+\.[a-z]{2,}',  # dominios sin protocolo
]
_HIDDEN_RE = re.compile("|".join(_HIDDEN_PATTERNS), re.IGNORECASE)


def _sanitize_message(text: str) -> str:
    """Elimina URLs y dominios del mensaje antes de enviarlo a Telegram."""
    return _HIDDEN_RE.sub("[redacted]", text).strip()


def _mask_cc(cc_full: str) -> str:
    parts  = cc_full.split("|")
    number = parts[0]
    rest   = "|" + "|".join(parts[1:]) if len(parts) > 1 else ""
    if len(number) >= 10:
        return f"{number[:6]}{'✦' * (len(number) - 10)}{number[-4:]}{rest}"
    return cc_full


def _user_line(username: str | None, user_id: int, db_user: any = None) -> str:
    user_str = f"@{username}" if username else f"<code>{user_id}</code>"
    if db_user:
        nick = getattr(db_user, "nick", "¿?")
        rank = getattr(db_user, "rank", "user").upper()
        if nick != "¿?":
            return f"<b>{nick}</b> [{rank}]"
    return user_str


def format_check_result(
    result:            CheckResult,
    cc_full:           str,
    bin_info:          dict,
    elapsed:           float = 0.0,
    remaining_credits: int | None = None,
    check_number:      int | None = None,
    username:          str | None = None,
    user_id:           int = 0,
    db_user:           any = None,
) -> str:
    brand   = bin_info.get("brand",        "N/A")
    btype   = bin_info.get("type",         "")
    level   = bin_info.get("level",        "")
    bank    = bin_info.get("bank",         "N/A")
    country = bin_info.get("country_name", "N/A")
    flag    = bin_info.get("country_flag", "")

    card_line = brand
    if btype and btype not in ("N/A", ""):
        card_line += f" {btype}"
    if level and level not in ("N/A", ""):
        card_line += f" · {level}"

    parts  = cc_full.split("|")
    cc_num = parts[0] if parts else cc_full
    cc_exp = f"{parts[1]}/{parts[2]}" if len(parts) >= 3 else "N/A"
    cc_cvv = parts[3] if len(parts) >= 4 else "N/A"

    user_str  = _user_line(username, user_id, db_user=db_user)
    time_str  = f"{elapsed:.1f}s"
    chk_tag   = f"#{check_number} · " if check_number else ""
    cred_str  = f"  💰 {remaining_credits}" if remaining_credits is not None else ""
    safe_msg  = _sanitize_message(result.message)

    # ══════════════════════════════════
    #  ✅  L I V E
    # ══════════════════════════════════
    if result.is_live:
        return (
            f"🎉 <b>¡LIVEEEEE!</b>\n"
            f"{SEP}\n\n"
            f"💳 <b>Tarjeta:</b> <code>{cc_num}</code>\n"
            f"📅 <b>Expiración:</b> <code>{cc_exp}</code>  🔐 <b>CVV:</b> <code>{cc_cvv}</code>\n\n"
            f"💎 <b>Detalles de la tarjeta</b>\n"
            f"   ┌─ 🏷️ <b>Marca:</b> {card_line}\n"
            f"   ├─ 🏦 <b>Banco:</b> {bank}\n"
            f"   └─ 🌍 <b>País:</b> {flag} {country}\n\n"
            f"⚔️ <b>Gate:</b> <code>{result.gate_name}</code>  ⏱️ <b>Tiempo:</b> {chk_tag}{time_str}{cred_str}\n"
            f"{SEP2}\n"
            f"📨 <b>Respuesta:</b> <blockquote>✅ <b>{safe_msg[:180]}</b></blockquote>\n"
            f"{SEP}\n"
            f"☠️ <i>CHK PIRATAS</i>  ·  👤 {user_str}"
        )

    # ══════════════════════════════════
    #  🛡️  3 D S
    # ══════════════════════════════════
    if result.is_3ds:
        masked = _mask_cc(cc_full)
        return (
            f"🛡️ <b>3D SECURE</b>\n"
            f"{SEP}\n\n"
            f"💳 <b>Tarjeta:</b> <code>{masked}</code>\n"
            f"💎 <b>Marca:</b> {card_line}\n"
            f"   ┌─ 🏦 <b>Banco:</b> {bank}\n"
            f"   └─ 🌍 <b>País:</b> {flag} {country}\n\n"
            f"⚔️ <b>Gate:</b> <code>{result.gate_name}</code>  ⏱️ <b>Tiempo:</b> {chk_tag}{time_str}{cred_str}\n"
            f"{SEP2}\n"
            f"📨 <b>Respuesta:</b> <blockquote>🛡️ <i>{safe_msg[:180]}</i></blockquote>\n"
            f"{SEP}\n"
            f"👤 {user_str}"
        )

    # ══════════════════════════════════
    #  ⚠️  E R R O R
    # ══════════════════════════════════
    if result.status == "ERROR":
        masked = _mask_cc(cc_full)
        return (
            f"⚠️ <b>ERROR EN LA VERIFICACIÓN</b>\n"
            f"{SEP}\n\n"
            f"💳 <b>Tarjeta:</b> <code>{masked}</code>\n"
            f"💎 <b>Marca:</b> {card_line}  ·  🌍 <b>País:</b> {flag} {country}\n\n"
            f"🔧 <b>Gate:</b> <code>{result.gate_name}</code>  ⏱️ <b>Tiempo:</b> {chk_tag}{time_str}\n"
            f"{SEP2}\n"
            f"📨 <b>Error:</b> <blockquote>⚠️ <i>{safe_msg[:180]}</i></blockquote>\n"
            f"{SEP2}\n"
            f"💡 <i>Intenta con otro gate o más tarde</i>"
        )

    # ══════════════════════════════════
    #  ❌  D E A D
    # ══════════════════════════════════
    masked = _mask_cc(cc_full)
    return (
        f"🚫 <b>DECLINEEEED</b>\n"
        f"{SEP}\n\n"
        f"💳 <b>Tarjeta:</b> <code>{masked}</code>\n"
        f"💎 <b>Marca:</b> {card_line}\n"
        f"   ┌─ 🏦 <b>Banco:</b> {bank}\n"
        f"   └─ 🌍 <b>País:</b> {flag} {country}\n\n"
        f"⚔️ <b>Gate:</b> <code>{result.gate_name}</code>  ⏱️ <b>Tiempo:</b> {chk_tag}{time_str}{cred_str}\n"
        f"{SEP2}\n"
        f"📨 <b>Respuesta:</b> <blockquote>🚫 <i>{safe_msg[:180]}</i></blockquote>\n"
        f"{SEP}\n"
        f"👤 {user_str}  ·  <i>Prueba con otra cc 💪</i>"
    )


def format_admin_live_notification(
    cc_full:   str,
    bin_info:  dict,
    gate_name: str,
    username:  str | None,
    user_id:   int,
    elapsed:   float,
) -> str:
    brand   = bin_info.get("brand",        "N/A")
    btype   = bin_info.get("type",         "")
    bank    = bin_info.get("bank",         "N/A")
    country = bin_info.get("country_name", "N/A")
    flag    = bin_info.get("country_flag", "")
    user_str = f"@{username}" if username else f"ID:{user_id}"

    return (
        f"🔔 <b>LIVE DETECTADO</b>\n"
        f"{SEP}\n"
        f"<code>{cc_full}</code>\n"
        f"💎 {brand} {btype}  ·  {bank}\n"
        f"🌍 {flag} {country}\n\n"
        f"⚔️ {gate_name}  ·  ⚡ {elapsed:.1f}s\n"
        f"👤 {user_str} (<code>{user_id}</code>)"
    )


def format_fakeid(identity: dict) -> str:
    gender_text = "Masculino" if identity["gender"] == "M" else "Femenino"
    flag        = identity.get("country_flag", "🌍")
    doc_label   = identity.get("doc_label", "Doc")
    doc_num     = identity.get("doc_num", identity.get("ssn", "N/A"))
    return (
        f"🪪 <b>IDENTIDAD GENERADA</b>  {flag}\n"
        f"{SEP}\n\n"
        f"👤 <b>Nombre:</b> <b>{identity['full_name']}</b>  (<b>{gender_text}</b>)\n"
        f"🎂 <b>Fecha de Nacimiento:</b> {identity['dob']}  ·  <b>Edad:</b> {identity['age']} años\n\n"
        f"📧 <b>Email:</b> <code>{identity['email']}</code>\n"
        f"📞 <b>Teléfono:</b> <code>{identity['phone']}</code>\n"
        f"🔒 <b>{doc_label}:</b> <code>{doc_num}</code>\n\n"
        f"📍 <b>Dirección:</b> <code>{identity['address']}</code>\n"
        f"   {identity['city']}, {identity['state']} {identity['zip_code']}\n"
        f"   {flag} {identity['country']}\n\n"
        f"🌐 <b>IP:</b> <code>{identity['ip']}</code>\n"
        f"<code>{identity['user_agent'][:65]}…</code>\n\n"
        f"{SEP}\n"
        f"<i>⚠️ Solo para fines de prueba</i>"
    )
