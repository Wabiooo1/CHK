"""
Gate de Square — CHK PIRATAS.
Flujo: Square Web Payments SDK → card nonce → Payments API charge.
⚠️  STUB: La lógica de red está pendiente de implementar.
"""
import asyncio
import json
import random
import string

import requests

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.gates.base import BaseGate, CheckResult

logger = get_logger("gates.square")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
SQUARE_PAYMENTS_API = "https://connect.squareup.com/v2/payments"
SQUARE_CARDS_API = "https://connect.squareup.com/v2/cards"


def _gen_idempotency_key() -> str:
    """Genera una clave de idempotencia única para Square."""
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=32))


def _sync_check(cc: str, month: str, year: str, cvv: str) -> CheckResult:
    """
    Flujo Square:
      1. GET sitio objetivo → extraer Square Application ID y Location ID
      2. POST a Square Web Payments SDK tokenize endpoint → obtener card nonce
      3. POST a Square Payments API /v2/payments con el nonce → resultado

    TODO: Implementar lógica real apuntando a sitio con Square integrado.
    """
    gate_name = "Square"

    # Validación de configuración
    if not all([settings.SQ_ACCESS_TOKEN, settings.SQ_APPLICATION_ID, settings.SQ_LOCATION_ID]):
        return CheckResult(
            status="ERROR",
            message="Gate Square no configurado. Revisa SQ_ACCESS_TOKEN, SQ_APPLICATION_ID, SQ_LOCATION_ID en .env",
            gate_name=gate_name,
            response_raw="",
            cc_bin=cc[:6],
        )

    from app.services.proxy_manager import proxy_manager
    session = requests.Session()
    _proxy  = proxy_manager.get_proxy() if proxy_manager.is_loaded else None
    if _proxy:
        session.proxies.update(_proxy.as_dict)
    session.headers.update({"User-Agent": UA})

    year_full = f"20{year}" if len(year) == 2 else year

    try:
        # ── TODO PASO 1: Obtener nonce del sitio objetivo ──
        # El SDK de Square genera el nonce en el browser. En automatización
        # se tokeniza contra la API de Square directamente con las credenciales.

        # ── TODO PASO 2: POST a Square Cards API para crear card on file ──
        # card_payload = {
        #     "idempotency_key": _gen_idempotency_key(),
        #     "source_id": "cnon:card-nonce-ok",  # En producción: nonce real del SDK
        #     "card": {
        #         "billing_address": {"postal_code": "10001"},
        #     }
        # }
        # r_card = session.post(
        #     SQUARE_CARDS_API,
        #     json=card_payload,
        #     headers={
        #         "Authorization": f"Bearer {settings.SQ_ACCESS_TOKEN}",
        #         "Content-Type": "application/json",
        #         "Square-Version": "2024-01-17",
        #     },
        #     timeout=25,
        # )
        # card_data = r_card.json()

        # ── TODO PASO 3: Crear payment con la card ──
        # payment_payload = {
        #     "idempotency_key": _gen_idempotency_key(),
        #     "amount_money": {"amount": int(settings.SQ_AMOUNT * 100), "currency": "USD"},
        #     "source_id": card_data["card"]["id"],
        #     "location_id": settings.SQ_LOCATION_ID,
        # }
        # r_pay = session.post(
        #     SQUARE_PAYMENTS_API,
        #     json=payment_payload,
        #     headers={
        #         "Authorization": f"Bearer {settings.SQ_ACCESS_TOKEN}",
        #         "Content-Type": "application/json",
        #         "Square-Version": "2024-01-17",
        #     },
        #     timeout=25,
        # )
        # pay_data = r_pay.json()
        # if pay_data.get("payment", {}).get("status") == "COMPLETED":
        #     return CheckResult(status="LIVE", message="Payment COMPLETED", ...)

        # ── PLACEHOLDER hasta implementar ──
        return CheckResult(
            status="ERROR",
            message="Gate Square pendiente de configuración. Agrega las variables SQ_* en .env",
            gate_name=gate_name,
            response_raw="STUB_NOT_IMPLEMENTED",
            cc_bin=cc[:6],
        )

    except requests.exceptions.Timeout:
        return CheckResult(
            status="ERROR", message="Connection timeout.",
            gate_name=gate_name, response_raw="Timeout", cc_bin=cc[:6],
        )
    except requests.exceptions.RequestException as e:
        return CheckResult(
            status="ERROR", message=f"Network error: {str(e)[:100]}",
            gate_name=gate_name, response_raw=str(e), cc_bin=cc[:6],
        )
    except Exception as e:
        logger.exception(f"[Square] Error inesperado: {e}")
        return CheckResult(
            status="ERROR", message=f"Error: {type(e).__name__}: {str(e)[:80]}",
            gate_name=gate_name, response_raw=str(e), cc_bin=cc[:6],
        )


class SquareGate(BaseGate):
    @property
    def name(self) -> str:
        return "Square"

    @property
    def command(self) -> str:
        return "sq"

    async def check(self, cc: str, month: str, year: str, cvv: str) -> CheckResult:
        return await asyncio.to_thread(_sync_check, cc, month, year, cvv)
