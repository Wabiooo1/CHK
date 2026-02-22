"""
Registro centralizado de gates para CHK PIRATAS.
"""
from app.core.config import settings
from app.core.logging import get_logger
from app.modules.gates.base import BaseGate
from app.modules.gates.stripe_gates.stripe import StripeGate
from app.modules.gates.stripe_gates.stripe6 import Stripe6Gate
from app.modules.gates.stripe_gates.stripe_se import StripeSEGate
from app.modules.gates.paypal.paypal import PayPalGate
from app.modules.gates.paypal.paypal_in import PayPalINGate
from app.modules.gates.authorize.authorize import AuthorizeGate
from app.modules.gates.braintree.braintree import BraintreeGate
from app.modules.gates.square.square import SquareGate
from app.modules.gates.nmi.nmi import NMIGate
from app.modules.gates.checkout.checkout import CheckoutGate
from app.modules.gates.odoo.odoo import OdooGate
from app.modules.gates.adyen.adyen import AdyenGate
from app.modules.gates.bigcommerce_az.bigcommerce_az import BigCommerceAZGate
from app.modules.gates.shopify.shopify import ShopifyGate
from app.modules.gates.vbv.vbv import VBVGate

logger = get_logger("services.gate_registry")


class GateRegistry:
    def __init__(self) -> None:
        self._gates: dict[str, BaseGate] = {}

    def register(self, gate: BaseGate) -> None:
        self._gates[gate.command] = gate
        # Registrar alias si existen
        if hasattr(gate, 'aliases'):
            for alias in gate.aliases:
                self._gates[alias] = gate
        logger.info(f"Gate registrado: {gate.name} (/{gate.command})")

    def get(self, command: str) -> BaseGate | None:
        return self._gates.get(command)

    def list_gates(self) -> list[dict]:
        result = []
        for cmd, gate in self._gates.items():
            result.append({
                "name": gate.name,
                "command": f"/{cmd}",
                "enabled": True,
            })
        return result

    @property
    def commands(self) -> list[str]:
        return list(self._gates.keys())


def create_registry() -> GateRegistry:
    """Crea y configura el registro de gates."""
    registry = GateRegistry()

    if settings.STRIPE_ENABLED:
        registry.register(StripeGate())
    if settings.STRIPE6_ENABLED:
        registry.register(Stripe6Gate())
    if settings.STRIPE_SE_ENABLED:
        registry.register(StripeSEGate())
    if settings.PAYPAL_ENABLED:
        registry.register(PayPalGate())
    if settings.PAYPAL_IN_ENABLED:
        registry.register(PayPalINGate())
    if settings.AUTHORIZE_ENABLED:
        registry.register(AuthorizeGate())
    if settings.BRAINTREE_ENABLED:
        registry.register(BraintreeGate())
    if settings.SQUARE_ENABLED:
        registry.register(SquareGate())
    if settings.NMI_ENABLED:
        registry.register(NMIGate())
    if settings.CHECKOUT_ENABLED:
        registry.register(CheckoutGate())
    if settings.ODOO_ENABLED:
        registry.register(OdooGate())
    if settings.ADYEN_ENABLED:
        registry.register(AdyenGate())
    if settings.BCAZ_ENABLED:
        registry.register(BigCommerceAZGate())
    if settings.SHOPIFY_ENABLED:
        registry.register(ShopifyGate())
    registry.register(VBVGate())

    logger.info(f"Gates activos: {len(registry.commands)} — {registry.commands}")
    return registry
