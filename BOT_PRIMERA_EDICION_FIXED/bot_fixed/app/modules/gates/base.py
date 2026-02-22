"""
Clase base para todos los gates de chequeo.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import requests


@dataclass
class CheckResult:
    """Resultado estandarizado de un chequeo."""
    status:       str
    message:      str
    gate_name:    str
    response_raw: str
    cc_bin:       str = ""
    error_code:   str = ""

    @property
    def is_live(self) -> bool:
        return self.status in ("LIVE", "APPROVED", "AUTORIZADA", "CHARGED")

    @property
    def is_3ds(self) -> bool:
        return "3DS" in self.status.upper()

    @property
    def emoji(self) -> str:
        if self.is_live:   return "✅"
        if self.is_3ds:    return "🟡"
        if self.status == "ERROR": return "⚠️"
        return "❌"


class BaseGate(ABC):
    """Interfaz base para todos los gates."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def command(self) -> str: ...

    @abstractmethod
    async def check(self, cc: str, month: str, year: str, cvv: str) -> CheckResult: ...

    # ── Proxy helper ────────────────────────────────────────────────────────
    def _make_session(self) -> tuple[requests.Session, Optional[object]]:
        """
        Crea una requests.Session con proxy inyectado (si hay disponibles).
        Retorna (session, proxy_usado) — proxy puede ser None.
        """
        from app.services.proxy_manager import proxy_manager
        session = requests.Session()
        proxy   = proxy_manager.inject(session)
        return session, proxy

    def _report_proxy_result(self, proxy, success: bool) -> None:
        """Reporta éxito/fallo al proxy manager para el circuito de fallos."""
        if proxy is None:
            return
        from app.services.proxy_manager import proxy_manager
        if success:
            proxy_manager.mark_success(proxy)
        else:
            proxy_manager.mark_failure(proxy)
