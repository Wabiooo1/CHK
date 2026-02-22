from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _to_int(value: str, field: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be an integer, got: {value!r}") from exc


def _to_float(value: str, field: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a number, got: {value!r}") from exc


@dataclass(frozen=True)
class Config:
    BOT_TOKEN:        str
    ADMIN_IDS:        frozenset   # conjunto de todos los admins
    ADMIN_ID:         int         # primer admin (compatibilidad legacy)
    DATABASE_URL:     str
    PROXY_URL:        str | None
    REQUEST_TIMEOUT:  float
    SUPPORT_URL:      str
    WELCOME_IMAGE_URL: str
    DEFAULT_COOLDOWN: int

    # ── Créditos ──
    INITIAL_CREDITS:          int
    CREDITS_PER_CHECK:        int
    VIP_UNLIMITED:            bool
    FREE_CREDITS_EXPIRE_HOURS: int
    REFERRAL_CREDITS:         int

    # ── Flags de gates ──
    STRIPE_ENABLED:    bool
    STRIPE6_ENABLED:   bool
    STRIPE_SE_ENABLED: bool
    PAYPAL_ENABLED:    bool
    PAYPAL_IN_ENABLED: bool
    AUTHORIZE_ENABLED: bool
    BRAINTREE_ENABLED: bool
    SQUARE_ENABLED:    bool
    NMI_ENABLED:       bool
    CHECKOUT_ENABLED:  bool
    ODOO_ENABLED:      bool
    ADYEN_ENABLED:     bool
    BCAZ_ENABLED:      bool
    SHOPIFY_ENABLED:   bool

    # ── Stripe — solo credenciales de login, todo lo demás es dinámico ──
    STRIPE_LOGIN_URL: str
    STRIPE_USERNAME:  str
    STRIPE_PASSWORD:  str

    # ── BuyShazam (gate Stripe 1.50$) ──
    BS_USERNAME: str
    BS_PASSWORD: str
    BS_EMAIL:    str

    # ── Authorize.Net — solo amount + fallback de credenciales AZ ──
    AZ_AMOUNT:            float  # Monto del cargo (default 42.9)
    AZ_AUTH_NET_NAME:     str    # Fallback si no se extrae del HTML
    AZ_AUTH_NET_CLIENT_KEY: str  # Fallback si no se extrae del HTML
    # retailer_guid, session_id, merchandise_id, token_id → extraídos dinámicamente

    # ── Braintree (pendiente configurar) ──
    BT_MERCHANT_ID:    str
    BT_TOKENIZATION_KEY: str
    BT_TARGET_URL:     str
    BT_AMOUNT:         float

    # ── Square (pendiente configurar) ──
    SQ_ACCESS_TOKEN:   str
    SQ_APPLICATION_ID: str
    SQ_LOCATION_ID:    str
    SQ_AMOUNT:         float

    # ── NMI (pendiente configurar) ──
    NMI_USERNAME: str
    NMI_PASSWORD: str
    NMI_AMOUNT:   float

    # ── Checkout.com (pendiente configurar) ──
    CKO_SECRET_KEY: str
    CKO_AMOUNT:     float

    # -- Shopify --
    SHOPIFY_SITE_URL:      str
    SHOPIFY_VARIANT_ID:    str
    SHOPIFY_COUNTRY_CODE:  str
    SHOPIFY_PROVINCE_CODE: str

    @classmethod
    def from_env(cls) -> "Config":
        bot_token = os.getenv("BOT_TOKEN", "").strip()
        if not bot_token:
            raise ValueError("BOT_TOKEN is required in environment variables.")

        _ids_raw = os.getenv("ADMIN_IDS", "") or os.getenv("ADMIN_ID", "0")
        admin_ids = frozenset(
            int(x.strip()) for x in _ids_raw.replace(",", " ").split()
            if x.strip().lstrip("-").isdigit()
        ) or frozenset([0])
        admin_id = next(iter(admin_ids))
        database_url     = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/piratas.db").strip()
        proxy_url        = os.getenv("PROXY_URL", "").strip() or None
        request_timeout  = _to_float(os.getenv("REQUEST_TIMEOUT", "30").strip(), "REQUEST_TIMEOUT")
        if request_timeout <= 0:
            raise ValueError("REQUEST_TIMEOUT must be greater than zero.")

        support_url       = os.getenv("SUPPORT_URL", "https://t.me/tu_usuario").strip()
        welcome_image_url = os.getenv("WELCOME_IMAGE_URL", "https://picsum.photos/seed/chk-piratas/1200/675.jpg").strip()
        default_cooldown  = _to_int(os.getenv("DEFAULT_COOLDOWN", "3").strip(), "DEFAULT_COOLDOWN")
        if default_cooldown < 0:
            raise ValueError("DEFAULT_COOLDOWN must be zero or positive.")

        initial_credits           = _to_int(os.getenv("INITIAL_CREDITS", "25").strip(), "INITIAL_CREDITS")
        credits_per_check         = _to_int(os.getenv("CREDITS_PER_CHECK", "1").strip(), "CREDITS_PER_CHECK")
        vip_unlimited             = os.getenv("VIP_UNLIMITED", "true").strip().lower() in ("true", "1", "yes")
        free_credits_expire_hours = _to_int(os.getenv("FREE_CREDITS_EXPIRE_HOURS", "48").strip(), "FREE_CREDITS_EXPIRE_HOURS")
        referral_credits          = _to_int(os.getenv("REFERRAL_CREDITS", "10").strip(), "REFERRAL_CREDITS")

        def _flag(key: str, default: str = "true") -> bool:
            return os.getenv(key, default).strip().lower() in ("true", "1", "yes")

        return cls(
            BOT_TOKEN=bot_token,
            ADMIN_IDS=admin_ids,
            ADMIN_ID=admin_id,
            DATABASE_URL=database_url,
            PROXY_URL=proxy_url,
            REQUEST_TIMEOUT=request_timeout,
            SUPPORT_URL=support_url,
            WELCOME_IMAGE_URL=welcome_image_url,
            DEFAULT_COOLDOWN=default_cooldown,
            INITIAL_CREDITS=initial_credits,
            CREDITS_PER_CHECK=credits_per_check,
            VIP_UNLIMITED=vip_unlimited,
            FREE_CREDITS_EXPIRE_HOURS=free_credits_expire_hours,
            REFERRAL_CREDITS=referral_credits,
            # Gates flags
            STRIPE_ENABLED=_flag("STRIPE_ENABLED"),
            STRIPE6_ENABLED=_flag("STRIPE6_ENABLED"),
            STRIPE_SE_ENABLED=_flag("STRIPE_SE_ENABLED"),
            PAYPAL_ENABLED=_flag("PAYPAL_ENABLED"),
            PAYPAL_IN_ENABLED=_flag("PAYPAL_IN_ENABLED"),
            AUTHORIZE_ENABLED=_flag("AUTHORIZE_ENABLED"),
            BRAINTREE_ENABLED=_flag("BRAINTREE_ENABLED", "false"),
            SQUARE_ENABLED=_flag("SQUARE_ENABLED", "false"),
            NMI_ENABLED=_flag("NMI_ENABLED", "false"),
            CHECKOUT_ENABLED=_flag("CHECKOUT_ENABLED", "false"),
            ODOO_ENABLED=_flag("ODOO_ENABLED", "true"),
            ADYEN_ENABLED=_flag("ADYEN_ENABLED", "true"),
            BCAZ_ENABLED=_flag("BCAZ_ENABLED", "true"),
            SHOPIFY_ENABLED=_flag("SHOPIFY_ENABLED", "false"),
            # Stripe
            STRIPE_LOGIN_URL=os.getenv("STRIPE_LOGIN_URL", "https://mysticker.ch/mein-konto/").strip(),
            STRIPE_USERNAME=os.getenv("STRIPE_USERNAME", "").strip(),
            STRIPE_PASSWORD=os.getenv("STRIPE_PASSWORD", "").strip(),
            # BuyShazam (Stripe 1.50$)
            BS_USERNAME=os.getenv("BS_USERNAME", "JuanMr01").strip(),
            BS_PASSWORD=os.getenv("BS_PASSWORD", "!8RmtWC9jPZWBts").strip(),
            BS_EMAIL=os.getenv("BS_EMAIL", "cuentanva0004@gmail.com").strip(),
            # Authorize
            AZ_AMOUNT=_to_float(os.getenv("AZ_AMOUNT", "42.9").strip(), "AZ_AMOUNT"),
            AZ_AUTH_NET_NAME=os.getenv("AZ_AUTH_NET_NAME", "").strip(),
            AZ_AUTH_NET_CLIENT_KEY=os.getenv("AZ_AUTH_NET_CLIENT_KEY", "").strip(),
            # Braintree
            BT_MERCHANT_ID=os.getenv("BT_MERCHANT_ID", "").strip(),
            BT_TOKENIZATION_KEY=os.getenv("BT_TOKENIZATION_KEY", "").strip(),
            BT_TARGET_URL=os.getenv("BT_TARGET_URL", "").strip(),
            BT_AMOUNT=_to_float(os.getenv("BT_AMOUNT", "1.00").strip(), "BT_AMOUNT"),
            # Square
            SQ_ACCESS_TOKEN=os.getenv("SQ_ACCESS_TOKEN", "").strip(),
            SQ_APPLICATION_ID=os.getenv("SQ_APPLICATION_ID", "").strip(),
            SQ_LOCATION_ID=os.getenv("SQ_LOCATION_ID", "").strip(),
            SQ_AMOUNT=_to_float(os.getenv("SQ_AMOUNT", "1.00").strip(), "SQ_AMOUNT"),
            # NMI
            NMI_USERNAME=os.getenv("NMI_USERNAME", "").strip(),
            NMI_PASSWORD=os.getenv("NMI_PASSWORD", "").strip(),
            NMI_AMOUNT=_to_float(os.getenv("NMI_AMOUNT", "1.00").strip(), "NMI_AMOUNT"),
            # Checkout.com
            CKO_SECRET_KEY=os.getenv("CKO_SECRET_KEY", "").strip(),
            CKO_AMOUNT=_to_float(os.getenv("CKO_AMOUNT", "1.00").strip(), "CKO_AMOUNT"),
            # Shopify
            SHOPIFY_SITE_URL=os.getenv("SHOPIFY_SITE_URL", "").strip(),
            SHOPIFY_VARIANT_ID=os.getenv("SHOPIFY_VARIANT_ID", "").strip(),
            SHOPIFY_COUNTRY_CODE=os.getenv("SHOPIFY_COUNTRY_CODE", "ES").strip(),
            SHOPIFY_PROVINCE_CODE=os.getenv("SHOPIFY_PROVINCE_CODE", "AB").strip(),
        )


settings = Config.from_env()
