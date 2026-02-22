"""
Caché de sesión autenticada para el gate Stripe.

Cambio v7: migrado de httpx a requests.Session.
El problema con httpx era que al reusar cookies como dict plano
la cookie jar no era equivalente a una sesión persistente real,
causando errores de credenciales al hacer el POST admin-ajax.

Solución: cachear el objeto requests.Session completo.
Las cookies, headers y el estado de la sesión viven dentro
del Session object — no hay que extraerlos ni reinyectarlos.
"""
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

import requests

from app.core.logging import get_logger

logger = get_logger("gates.stripe.session")

# TTL de la sesión cacheada en segundos (20 min)
SESSION_TTL = 20 * 60

# Lock threading (compatible con asyncio.to_thread)
_login_lock = threading.Lock()


@dataclass
class StripeSession:
    session:         requests.Session   # objeto completo, cookies incluidas
    stripe_pk:       str
    ajax_nonce:      str
    ajax_url:        str
    add_payment_url: str
    base_url:        str
    ua:              str
    muid:            str
    sid:             str
    proxy:           Optional[str]
    created_at:      float = field(default_factory=time.time)

    def is_valid(self) -> bool:
        return (time.time() - self.created_at) < SESSION_TTL

    def age_str(self) -> str:
        age = int(time.time() - self.created_at)
        return f"{age//60}m{age%60}s"


_cached_session: Optional[StripeSession] = None


def get_cached_session() -> Optional[StripeSession]:
    global _cached_session
    if _cached_session and _cached_session.is_valid():
        return _cached_session
    _cached_session = None
    return None


def invalidate_session() -> None:
    global _cached_session
    _cached_session = None
    logger.info("[Stripe] Sesión invalidada")


def build_session(
    login_url: str,
    username:  str,
    password:  str,
    ua:        str,
    proxy:     Optional[str],
    nav_headers_fn,
    extract_nonce_fn,
    extract_pk_fn,
    extract_ajax_nonce_fn,
    gen_guid_fn,
) -> Optional["StripeSession"]:
    """
    Login completo con requests.Session y cachea el resultado.
    Llamar siempre bajo _login_lock para evitar logins concurrentes.
    """
    global _cached_session

    base_url         = login_url.rstrip("/").rsplit("/mein-konto", 1)[0]
    payment_list_url = f"{base_url}/mein-konto/payment-methods/"
    add_payment_url  = f"{base_url}/mein-konto/add-payment-method/"
    ajax_url         = f"{base_url}/wp-admin/admin-ajax.php"

    session = requests.Session()
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})

    try:
        # Paso 1: GET login → nonce
        r1 = session.get(login_url, headers=nav_headers_fn(ua, base_url + "/"), timeout=25)
        r1.raise_for_status()
        login_nonce = extract_nonce_fn(r1.text, "woocommerce-login-nonce")
        if not login_nonce:
            logger.warning("[Stripe] login-nonce no encontrado")
            return None

        # Paso 2: POST login
        r2 = session.post(
            login_url,
            headers={
                **nav_headers_fn(ua, login_url),
                "content-type": "application/x-www-form-urlencoded",
                "origin": base_url,
            },
            data={
                "username":                username,
                "password":                password,
                "woocommerce-login-nonce": login_nonce,
                "_wp_http_referer":        "/mein-konto/",
                "login":                   "Anmelden",
            },
            timeout=25,
            allow_redirects=True,
        )
        if not any(kw in r2.text for kw in ["Abmelden", "Logout", "log-out", "woocommerce_logged_in"]):
            logger.warning("[Stripe] Login fallido — credenciales incorrectas o sesión bloqueada")
            return None

        # Paso 3: warm-up payment-methods
        session.get(payment_list_url, headers=nav_headers_fn(ua, login_url), timeout=25)

        # Paso 4: GET add-payment-method → PK + nonce AJAX
        r4 = session.get(add_payment_url, headers=nav_headers_fn(ua, payment_list_url), timeout=25)
        r4.raise_for_status()

        stripe_pk  = extract_pk_fn(r4.text)
        ajax_nonce = extract_ajax_nonce_fn(r4.text)

        if not stripe_pk or not ajax_nonce:
            logger.warning(f"[Stripe] PK={bool(stripe_pk)} nonce={bool(ajax_nonce)} — sesión incompleta")
            return None

        # muid/sid desde la cookie jar nativa de requests
        muid = session.cookies.get("__stripe_mid") or gen_guid_fn()
        sid  = session.cookies.get("__stripe_sid") or gen_guid_fn()

        sess = StripeSession(
            session=session,
            stripe_pk=stripe_pk,
            ajax_nonce=ajax_nonce,
            ajax_url=ajax_url,
            add_payment_url=add_payment_url,
            base_url=base_url,
            ua=ua,
            muid=muid,
            sid=sid,
            proxy=proxy,
        )
        _cached_session = sess
        logger.info(f"[Stripe] Sesión cacheada — PK={stripe_pk[:20]}... TTL={SESSION_TTL//60}min")
        return sess

    except Exception as e:
        logger.warning(f"[Stripe] Error construyendo sesión: {e}")
        return None
