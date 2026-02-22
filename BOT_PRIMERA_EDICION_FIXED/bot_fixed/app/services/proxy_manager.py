"""
Gestor de Proxies — CHK PIRATAS
Lee proxies.txt, valida latencia para ip:port simples,
y proporciona proxies a los gates de forma rotativa.

Formatos soportados en proxies.txt:
  1. host:port:user:pass   (autenticado — Oculus u otros)
  2. ip:port               (sin auth — se valida con ping < 500ms)
  3. user:pass@host:port   (formato alternativo autenticado)
  4. Líneas vacías o con # son ignoradas
"""
import asyncio
import os
import random
import time
from dataclasses import dataclass, field
from typing import Optional

import requests

from app.core.logging import get_logger

logger = get_logger("services.proxy_manager")

PROXY_FILE = os.path.join("data", "proxies.txt")
PING_TIMEOUT  = 5      # segundos máx para el ping
MAX_LATENCY   = 500    # ms — umbral para proxies ip:port sin auth
PING_URL      = "https://httpbin.org/ip"   # URL ligera para medir latencia


# ── Modelo ───────────────────────────────────────────────────────────────────
@dataclass
class Proxy:
    host:     str
    port:     str
    user:     Optional[str] = None
    password: Optional[str] = None
    latency:  Optional[int] = None   # ms — solo para ip:port sin auth
    valid:    bool           = True
    failures: int            = 0

    @property
    def authenticated(self) -> bool:
        return bool(self.user and self.password)

    @property
    def url(self) -> str:
        if self.authenticated:
            return f"http://{self.user}:{self.password}@{self.host}:{self.port}"
        return f"http://{self.host}:{self.port}"

    @property
    def as_dict(self) -> dict:
        """Formato para requests.Session.proxies"""
        return {"http": self.url, "https": self.url}

    def __str__(self) -> str:
        auth = f"{self.user}:***@" if self.authenticated else ""
        lat  = f" [{self.latency}ms]" if self.latency is not None else ""
        return f"{auth}{self.host}:{self.port}{lat}"


# ── Parser ───────────────────────────────────────────────────────────────────
def _parse_line(line: str) -> Optional[Proxy]:
    """
    Parsea una línea del archivo de proxies.
    Soporta:
      host:port:user:pass
      ip:port
      user:pass@host:port
    """
    line = line.strip()
    if not line or line.startswith("#"):
        return None

    # Formato: user:pass@host:port
    if "@" in line:
        auth_part, host_part = line.rsplit("@", 1)
        parts_host = host_part.split(":")
        parts_auth = auth_part.split(":", 1)
        if len(parts_host) >= 2 and len(parts_auth) == 2:
            return Proxy(
                host=parts_host[0],
                port=parts_host[1],
                user=parts_auth[0],
                password=parts_auth[1],
            )

    parts = line.split(":")
    if len(parts) == 4:
        # host:port:user:pass  (formato Oculus y similares)
        return Proxy(host=parts[0], port=parts[1], user=parts[2], password=parts[3])
    elif len(parts) == 2:
        # ip:port  (sin auth — necesita validación de latencia)
        if parts[0] and parts[1].isdigit():
            return Proxy(host=parts[0], port=parts[1])

    logger.warning(f"Línea de proxy no reconocida: {line!r}")
    return None


# ── Ping / validación ────────────────────────────────────────────────────────
def _ping_proxy(proxy: Proxy, target_url: str = PING_URL) -> Optional[int]:
    """
    Hace un GET a target_url a través del proxy.
    Retorna latencia en ms o None si falla / supera MAX_LATENCY.
    Solo se usa para proxies sin autenticación (ip:port).
    """
    try:
        start = time.perf_counter()
        r = requests.get(
            target_url,
            proxies=proxy.as_dict,
            timeout=PING_TIMEOUT,
        )
        elapsed = int((time.perf_counter() - start) * 1000)
        if r.status_code == 200:
            return elapsed
        return None
    except Exception:
        return None


def _validate_proxy(proxy: Proxy, gate_url: str = PING_URL) -> bool:
    """
    Valida un proxy:
    - Autenticados: se aceptan directamente (confía en el proveedor)
    - ip:port sin auth: hace ping y exige < MAX_LATENCY ms
    """
    if proxy.authenticated:
        proxy.valid   = True
        proxy.latency = None
        return True

    lat = _ping_proxy(proxy, gate_url)
    if lat is not None and lat < MAX_LATENCY:
        proxy.latency = lat
        proxy.valid   = True
        logger.debug(f"Proxy válido: {proxy} → {lat}ms")
        return True
    else:
        proxy.valid   = False
        proxy.latency = lat
        logger.debug(f"Proxy rechazado: {proxy} → {lat}ms (máx {MAX_LATENCY}ms)")
        return False


# ── Manager principal ────────────────────────────────────────────────────────
class ProxyManager:
    """
    Gestor rotativo de proxies.
    - Carga proxies.txt al iniciar
    - Valida ip:port con ping
    - Rotación round-robin con fallback a random
    - Marca proxies como fallidos tras N errores consecutivos
    """

    MAX_FAILURES = 3   # fallos consecutivos antes de desactivar un proxy

    def __init__(self, proxy_file: str = PROXY_FILE):
        self._file   = proxy_file
        self._pool:  list[Proxy] = []
        self._index: int         = 0
        self._loaded: bool       = False

    def load(self, gate_url: str = PING_URL) -> int:
        """
        Carga y valida todos los proxies del archivo.
        Retorna cantidad de proxies válidos.
        """
        if not os.path.exists(self._file):
            logger.warning(f"proxies.txt no encontrado en: {self._file}")
            return 0

        raw_proxies: list[Proxy] = []
        with open(self._file, encoding="utf-8", errors="ignore") as f:
            for line in f:
                p = _parse_line(line)
                if p:
                    raw_proxies.append(p)

        logger.info(f"Proxies leídos: {len(raw_proxies)} — validando ip:port...")

        valid = []
        auth_count = 0
        ping_count = 0

        for p in raw_proxies:
            if p.authenticated:
                p.valid = True
                valid.append(p)
                auth_count += 1
            else:
                if _validate_proxy(p, gate_url):
                    valid.append(p)
                    ping_count += 1

        self._pool   = valid
        self._index  = 0
        self._loaded = True

        logger.info(
            f"Proxies válidos: {len(valid)} "
            f"(autenticados={auth_count}, ip:port<{MAX_LATENCY}ms={ping_count})"
        )
        return len(valid)

    def reload(self, gate_url: str = PING_URL) -> int:
        """Recarga el archivo de proxies en caliente."""
        self._pool   = []
        self._loaded = False
        return self.load(gate_url)

    @property
    def available(self) -> list[Proxy]:
        return [p for p in self._pool if p.valid]

    @property
    def count(self) -> int:
        return len(self.available)

    @property
    def is_loaded(self) -> bool:
        return self._loaded and len(self._pool) > 0

    def get_proxy(self) -> Optional[Proxy]:
        """
        Devuelve el siguiente proxy válido en rotación round-robin.
        Retorna None si no hay proxies disponibles.
        """
        pool = self.available
        if not pool:
            return None

        # Round-robin
        self._index = self._index % len(pool)
        proxy = pool[self._index]
        self._index += 1
        return proxy

    def get_random_proxy(self) -> Optional[Proxy]:
        """Devuelve un proxy aleatorio válido."""
        pool = self.available
        return random.choice(pool) if pool else None

    def mark_failure(self, proxy: Proxy) -> None:
        """Registra un fallo en el proxy. Lo desactiva tras MAX_FAILURES."""
        proxy.failures += 1
        if proxy.failures >= self.MAX_FAILURES:
            proxy.valid = False
            logger.warning(
                f"Proxy desactivado tras {proxy.failures} fallos: {proxy}"
            )

    def mark_success(self, proxy: Proxy) -> None:
        """Resetea el contador de fallos."""
        proxy.failures = 0

    def inject(self, session: requests.Session, proxy: Optional[Proxy] = None) -> Optional[Proxy]:
        """
        Inyecta un proxy en una requests.Session.
        Si proxy=None, elige uno automáticamente.
        Retorna el proxy usado (o None si no había).
        """
        if proxy is None:
            proxy = self.get_proxy()
        if proxy is None:
            return None
        session.proxies.update(proxy.as_dict)
        return proxy

    def stats(self) -> dict:
        total   = len(self._pool)
        active  = len(self.available)
        dead    = total - active
        auth    = sum(1 for p in self._pool if p.authenticated and p.valid)
        no_auth = active - auth
        return {
            "total":    total,
            "active":   active,
            "dead":     dead,
            "auth":     auth,
            "no_auth":  no_auth,
        }


# ── Instancia global (singleton) ─────────────────────────────────────────────
proxy_manager = ProxyManager()
