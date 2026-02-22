"""
Gate de NMI (Network Merchants Inc.) — CHK PIRATAS.
Flujo: Direct Post API → respuesta XML/text plana.
⚠️  STUB: La lógica de red está pendiente de implementar.

NMI es una de las APIs más simples: un solo POST con todos los datos.
"""
import asyncio

import requests

from app.core.config import settings
from app.core.logging import get_logger
from app.modules.gates.base import BaseGate, CheckResult

logger = get_logger("gates.nmi")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
NMI_API_URL = "https://secure.networkmerchants.com/api/transact.php"


def _parse_nmi_response(text: str) -> dict:
    """
    Parsea la respuesta plana de NMI: key=value&key2=value2.
    Campos clave: response (1=aprobado, 2=declinado, 3=error),
                  responsetext, authcode, transactionid, avsresponse, cvvresponse.
    """
    result = {}
    for pair in text.split("&"):
        if "=" in pair:
            k, _, v = pair.partition("=")
            result[k.strip()] = v.strip()
    return result


def _sync_check(cc: str, month: str, year: str, cvv: str) -> CheckResult:
    """
    Flujo NMI Direct Post:
      1. POST a secure.networkmerchants.com/api/transact.php con credenciales + datos CC
      2. Parsear respuesta plana response=1/2/3

    TODO: Apuntar a endpoint real de NMI o sitio que use NMI como procesador.
    """
    gate_name = "NMI"

    # Validación de configuración
    if not all([settings.NMI_USERNAME, settings.NMI_PASSWORD]):
        return CheckResult(
            status="ERROR",
            message="Gate NMI no configurado. Revisa NMI_USERNAME y NMI_PASSWORD en .env",
            gate_name=gate_name,
            response_raw="",
            cc_bin=cc[:6],
        )

    year_full = f"20{year}" if len(year) == 2 else year
    exp_date = f"{month.zfill(2)}{year_full[-2:]}"  # Formato MMYY

    try:
        # ── TODO: Direct Post a NMI ──
        # payload = {
        #     "username":   settings.NMI_USERNAME,
        #     "password":   settings.NMI_PASSWORD,
        #     "type":       "auth",          # "auth" = solo autorización sin cargo
        #     "amount":     str(settings.NMI_AMOUNT),
        #     "ccnumber":   cc,
        #     "ccexp":      exp_date,        # MMYY
        #     "cvv":        cvv,
        #     "firstname":  "John",
        #     "lastname":   "Smith",
        #     "address1":   "1234 Main St",
        #     "city":       "New York",
        #     "state":      "NY",
        #     "zip":        "10001",
        #     "country":    "US",
        #     "email":      "test@example.com",
        #     "orderid":    f"CHK-{int(time.time())}",
        # }
        # r = requests.post(
        #     NMI_API_URL,
        #     data=payload,
        #     headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"},
        #     timeout=25,
        # )
        # parsed = _parse_nmi_response(r.text)
        #
        # response_code = parsed.get("response", "3")
        # response_text = parsed.get("responsetext", "No response")
        # auth_code     = parsed.get("authcode", "")
        #
        # if response_code == "1":
        #     return CheckResult(status="LIVE",  message=f"Approved | Auth: {auth_code}", ...)
        # elif response_code == "2":
        #     return CheckResult(status="DEAD",  message=f"Declined: {response_text}", ...)
        # else:
        #     return CheckResult(status="ERROR", message=f"NMI Error: {response_text}", ...)

        # ── PLACEHOLDER hasta implementar ──
        return CheckResult(
            status="ERROR",
            message="Gate NMI pendiente de configuración. Agrega NMI_USERNAME y NMI_PASSWORD en .env",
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
        logger.exception(f"[NMI] Error inesperado: {e}")
        return CheckResult(
            status="ERROR", message=f"Error: {type(e).__name__}: {str(e)[:80]}",
            gate_name=gate_name, response_raw=str(e), cc_bin=cc[:6],
        )


class NMIGate(BaseGate):
    @property
    def name(self) -> str:
        return "NMI"

    @property
    def command(self) -> str:
        return "nmi"

    async def check(self, cc: str, month: str, year: str, cvv: str) -> CheckResult:
        return await asyncio.to_thread(_sync_check, cc, month, year, cvv)
