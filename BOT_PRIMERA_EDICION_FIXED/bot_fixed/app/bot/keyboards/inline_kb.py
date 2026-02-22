"""
Teclados inline — CHK PIRATAS
UI rediseñada: más visual, jerarquía clara, emojis consistentes.
"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def get_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚔️ Gates",        callback_data="gates"),
            InlineKeyboardButton(text="🛠 Herramientas", callback_data="tools"),
        ],
        [
            InlineKeyboardButton(text="👤 Mi Perfil",    callback_data="profile"),
            InlineKeyboardButton(text="💎 VIP",          callback_data="buy"),
        ],
        [
            InlineKeyboardButton(text="📜 Comandos",     callback_data="help"),
            InlineKeyboardButton(text="🔗 Referidos",    callback_data="referral"),
        ],
    ])


def get_gates_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚡ Stripe",        callback_data="gate_stripe"),
            InlineKeyboardButton(text="🅿️ PayPal",       callback_data="gate_paypal"),
        ],
        [
            InlineKeyboardButton(text="🟣 Adyen",         callback_data="gate_adyen"),
            InlineKeyboardButton(text="🛒 BigCommerce",   callback_data="gate_bcaz"),
        ],
        [
            InlineKeyboardButton(text="🔵 Stripe 6$",     callback_data="gate_stripe6"),
            InlineKeyboardButton(text="🏪 Odoo",          callback_data="gate_odoo"),
        ],
        [
            InlineKeyboardButton(text="🛡️ VBV Lookup",    callback_data="gate_vbv"),
        ],
        [
            InlineKeyboardButton(text="❓ Cómo usar",    callback_data="gate_help"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Volver",       callback_data="start"),
        ],
    ])


def get_tools_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔥 Generar CC",   callback_data="tool_gen"),
            InlineKeyboardButton(text="🔍 BIN Lookup",   callback_data="tool_bin"),
        ],
        [
            InlineKeyboardButton(text="💳 Extras",       callback_data="tool_extra"),
            InlineKeyboardButton(text="🪪 Fake ID",      callback_data="tool_fakeid"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Volver",       callback_data="start"),
        ],
    ])


def get_vip_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔑 Canjear Key",      callback_data="vip_claim"),
        ],
        [
            InlineKeyboardButton(text="💬 Contactar Admin",  url="https://t.me/tu_usuario"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Volver",           callback_data="start"),
        ],
    ])


def get_profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Actualizar",   callback_data="profile"),
            InlineKeyboardButton(text="💎 Ir a VIP",     callback_data="buy"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Volver",       callback_data="start"),
        ],
    ])


def get_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Volver al menú", callback_data="start")],
    ])


def get_confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Confirmar", callback_data=f"confirm_{action}"),
            InlineKeyboardButton(text="❌ Cancelar",  callback_data="start"),
        ],
    ])


def get_gate_detail_keyboard(gate_cmd: str) -> InlineKeyboardMarkup:
    """Teclado para la pantalla de detalle de un gate."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"▶️ Usar /{gate_cmd}", switch_inline_query_current_chat=f"/{gate_cmd} "),
        ],
        [
            InlineKeyboardButton(text="⬅️ Gates",    callback_data="gates"),
            InlineKeyboardButton(text="🏠 Inicio",   callback_data="start"),
        ],
    ])
