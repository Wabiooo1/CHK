"""
Gate de Checkout.com — CHK PIRATAS.
Flujo: Unified Payments API → /payments con full card details.
⚠️  STUB: La lógica de red está pendiente de implementar.
"""
import asyncio
import json
import random
import string
import time

import requests

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.gates.base import BaseGate, CheckResult

logger = get_logger("gates.checkout")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
CKO_PAYMENTS_URL = "https://api.checkout.com/payments"


def _gen_reference() -> str:
    return "ORD-" + "".join(random.choices(string.digits, k=10))


def _sync_check(cc: str, month: str, year: str, cvv: str) -> CheckResult:
    """
    Flujo Checkout.com Unified Payments API:
      1. POST /payments con source.type="card" y los datos de la tarjeta
      2. Analizar approved, response_summary, risk.flagged

    Es una de las APIs más directas: no requiere tokenización previa.
    TODO: Agregar CKO_SECRET_KEY real en .env.
    """
    gate_name = "Checkout"

    # Validación de configuración
    if not settings.CKO_SECRET_KEY:
        return CheckResult(
            status="ERROR",
            message="Gate Checkout.com no configurado. Revisa CKO_SECRET_KEY en .env",
            gate_name=gate_name,
            response_raw="",
            cc_bin=cc[:6],
        )

    year_full = f"20{year}" if len(year) == 2 else year

    try:
        # ── TODO: POST a Checkout.com Unified Payments API ──
        # payload = {
        #     "source": {
        #         "type": "card",
        #         "number": cc,
        #         "expiry_month": int(month),
        #         "expiry_year": int(year_full),
        #         "cvv": cvv,
        #         "billing_address": {
        #             "address_line1": "1 Main St",
        #             "city": "New York",
        #             "state": "NY",
        #             "zip": "10001",
        #             "country": "US",
        #         },
        #     },
        #     "amount": int(settings.CKO_AMOUNT * 100),  # En centavos
        #     "currency": "USD",
        #     "reference": _gen_reference(),
        #     "capture": False,  # Solo autorización, sin captura
        #     "3ds": {"enabled": False},
        # }
        # r = requests.post(
        #     CKO_PAYMENTS_URL,
        #     json=payload,
        #     headers={
        #         "Authorization": settings.CKO_SECRET_KEY,
        #         "Content-Type": "application/json",
        #         "User-Agent": UA,
        #     },
        #     timeout=30,
        # )
        # data = r.json()
        #
        # if data.get("approved") is True:
        #     summary = data.get("response_summary", "Approved")
        #     return CheckResult(status="LIVE", message=f"Approved: {summary}", ...)
        # elif data.get("status") == "Declined":
        #     code    = data.get("response_code", "")
        #     summary = data.get("response_summary", "Declined")
        #     return CheckResult(status="DEAD", message=f"{code}: {summary}", ...)
        # elif data.get("status") == "Pending":
        #     return CheckResult(status="3DS", message="3D Secure required", ...)
        # else:
        #     return CheckResult(status="ERROR", message=f"Unexpected: {data.get('status')}", ...)

        # ── PLACEHOLDER hasta implementar ──
        return CheckResult(
            status="ERROR",
            message="Gate Checkout.com pendiente de configuración. Agrega CKO_SECRET_KEY en .env",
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
        logger.exception(f"[Checkout] Error inesperado: {e}")
        return CheckResult(
            status="ERROR", message=f"Error: {type(e).__name__}: {str(e)[:80]}",
            gate_name=gate_name, response_raw=str(e), cc_bin=cc[:6],
        )


class CheckoutGate(BaseGate):
    @property
    def name(self) -> str:
        return "Checkout"

    @property
    def command(self) -> str:
        return "cko"

    async def check(self, cc: str, month: str, year: str, cvv: str) -> CheckResult:
        return await asyncio.to_thread(_sync_check, cc, month, year, cvv)
