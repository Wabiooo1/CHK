"""
Handler de herramientas — CHK PIRATAS.
H. Generador mejorado: /gen <bin> [cantidad] con parámetros opcionales.
"""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.constants import constants
from app.core.logging import get_logger
from app.modules.bin_lookup.manager import lookup_bin
from app.utils.fakeid import generate_fake_identity
from app.utils.formatters import format_fakeid
from app.utils.generator import Generator
from app.utils.scraper import get_extras

logger = get_logger("handlers.tools")

router = Router()


@router.message(Command("gen"))
async def cmd_gen(message: Message) -> None:
    """
    H. Generador mejorado.
    Uso: /gen <bin|bin|mes|año|cvv> [cantidad]
    Ejemplos:
      /gen 441111
      /gen 441111 20
      /gen 441111|12|2026 10
      /gen 441111|12|2026|xxx 5
    """
    c = constants
    parts = message.text.strip().split()

    if len(parts) < 2:
        await message.reply(
            f"{c.FIRE} <b>GENERADOR DE TARJETAS</b> {c.CARD}\n"
            f"{c.LINE_DOUBLE}\n\n"
            f"{c.INFO} <b>Uso:</b>\n"
            f"<blockquote><code>/gen &lt;bin&gt; [cantidad]</code></blockquote>\n\n"
            f"{c.SPARKLE} <b>Ejemplos:</b>\n"
            f"   • <code>/gen 441111</code> — 10 CCs\n"
            f"   • <code>/gen 441111 20</code> — 20 CCs\n"
            f"   • <code>/gen 441111|12|2026</code> — mes y año fijos\n"
            f"   • <code>/gen 441111|12|2026|xxx 5</code> — CVV aleatorio\n\n"
            f"{c.TARGET} Cantidad máxima: <b>50</b> por generación",
            parse_mode="HTML",
        )
        return

    bin_str = parts[1].strip()

    # Parsear cantidad opcional
    quantity = 10
    if len(parts) > 2:
        try:
            quantity = max(1, min(int(parts[2]), 50))
        except ValueError:
            pass

    try:
        gen = Generator(bin_str, quantity=quantity)
        ccs = gen.generate_ccs()
    except Exception as e:
        await message.reply(
            f"{c.CROSS} <b>ERROR AL GENERAR</b>\n\n"
            f"{c.WARN} <code>{e}</code>\n\n"
            f"{c.INFO} Verifica que el BIN sea válido.",
            parse_mode="HTML",
        )
        return

    bin_info = await lookup_bin(bin_str[:6])

    # Formatear lista de CCs en bloque copiable
    ccs_list = ccs if isinstance(ccs, list) else ccs.split("\n")
    ccs_display = "\n".join(ccs_list)

    # Info del BIN resumida
    brand   = bin_info.get("brand", "N/A")
    btype   = bin_info.get("type", "N/A")
    country = bin_info.get("country_name", "N/A")
    flag    = bin_info.get("country_flag", "")
    bank    = bin_info.get("bank", "N/A")

    text = (
        f"{c.FIRE} <b>TARJETAS GENERADAS</b> {c.SPARKLE}\n"
        f"{c.LINE_DOUBLE}\n"
        f"<b>BIN:</b> <code>{bin_str[:6]}</code> · {brand} {btype} · {country} {flag}\n"
        f"🏦 <b>Banco:</b> {bank}\n"
        f"{c.LINE_THIN}\n\n"
        f"<code>{ccs_display}</code>\n\n"
        f"{c.LINE_DOUBLE}\n"
        f"<i>{c.CHECK} {quantity} tarjetas · Algoritmo Luhn ✓</i>"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("bin"))
async def cmd_bin(message: Message) -> None:
    """Muestra información de un BIN."""
    c = constants
    parts = message.text.strip().split()

    if len(parts) < 2:
        await message.reply(
            f"{c.GLOBE} <b>CONSULTA DE BIN</b>\n\n"
            f"Uso: <code>/bin &lt;bin&gt;</code>\n"
            f"Ejemplo: <code>/bin 411111</code>",
            parse_mode="HTML",
        )
        return

    bin_str = parts[1].strip()[:6]
    if not bin_str.isdigit() or len(bin_str) < 6:
        await message.reply(f"{c.CROSS} El BIN debe tener al menos 6 dígitos numéricos.", parse_mode="HTML")
        return

    bin_info = await lookup_bin(bin_str)

    brand   = bin_info.get("brand", "N/A")
    btype   = bin_info.get("type", "N/A")
    level   = bin_info.get("level", "N/A")
    bank    = bin_info.get("bank", "N/A")
    country = bin_info.get("country_name", "N/A")
    flag    = bin_info.get("country_flag", "")

    text = (
        f"{c.GLOBE} <b>BIN LOOKUP</b>\n"
        f"{c.LINE_DOUBLE}\n\n"
        f"💳 <code>{bin_str}</code> · {flag} {country}\n\n"
        f"   ┌─ 🏷️ <b>Marca:</b> <code>{brand}</code>\n"
        f"   ├─ 📋 <b>Tipo:</b>  <code>{btype}</code>\n"
        f"   ├─ ⭐ <b>Nivel:</b> <code>{level}</code>\n"
        f"   └─ 🏦 <b>Banco:</b> <code>{bank}</code>\n\n"
        f"{c.LINE_DOUBLE}"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("extra"))
async def cmd_extra(message: Message) -> None:
    """Obtiene CCs extras por BIN."""
    c = constants
    parts = message.text.strip().split()

    if len(parts) < 2:
        await message.reply(
            f"{c.CARD} <b>EXTRAS POR BIN</b>\n\n"
            f"Uso: <code>/extra &lt;bin&gt;</code>",
            parse_mode="HTML",
        )
        return

    bin_str = parts[1].strip()[:6]
    processing = await message.reply(
        f"{c.ROCKET} Buscando extras para <code>{bin_str}</code>...",
        parse_mode="HTML",
    )

    extras = await get_extras(bin_str)
    if not extras:
        await processing.edit_text(
            f"{c.CROSS} No se encontraron extras para BIN <code>{bin_str}</code>\n\n"
            f"{c.INFO} Prueba con <code>/gen {bin_str}</code> para generar tarjetas.",
            parse_mode="HTML",
        )
        return

    ccs_text = "\n".join(extras[:15])
    text = (
        f"{c.TREASURE} <b>EXTRAS ENCONTRADOS</b>\n"
        f"{c.LINE_DOUBLE}\n"
        f"<b>BIN:</b> <code>{bin_str}</code> · <b>Encontradas:</b> <code>{len(extras)}</code>\n"
        f"{c.LINE_THIN}\n\n"
        f"<code>{ccs_text}</code>\n\n"
        f"{c.LINE_DOUBLE}"
    )
    await processing.edit_text(text, parse_mode="HTML")


@router.message(Command("fakeid"))
async def cmd_fakeid(message: Message) -> None:
    """Genera identidad falsa. Uso: /fakeid [país]"""
    from app.utils.fakeid import generate_fake_identity, list_countries, resolve_country

    parts   = message.text.strip().split(None, 1)
    country = parts[1].strip() if len(parts) > 1 else "us"
    code    = resolve_country(country)
    identity = generate_fake_identity(code)
    text     = format_fakeid(identity)
    await message.reply(text, parse_mode="HTML")


@router.message(Command("fakelist"))
async def cmd_fakelist(message: Message) -> None:
    """Lista los países disponibles para /fakeid"""
    from app.utils.fakeid import list_countries
    countries = list_countries()
    lines = "\n".join(f"{flag} <code>{code}</code>  {name}" for code, name, flag in countries)
    await message.reply(
        f"🌍 <b>Países disponibles para /fakeid</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{lines}\n\n"
        f"<b>Uso:</b> <code>/fakeid colombia</code>\n"
        f"También: <code>/fakeid co</code>, <code>/fakeid mexico</code>, etc.",
        parse_mode="HTML",
    )
