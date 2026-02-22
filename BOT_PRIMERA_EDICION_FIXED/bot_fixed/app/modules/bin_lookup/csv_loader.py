"""
Cargador de BINs desde CSV a RAM — CHK PIRATAS.
Lookup instantáneo sin API ni DB para BINs conocidos.

Formato CSV esperado:
  440687,"PR","🇵🇷","VISA","DEBIT","CLASSIC","BANCO SANTANDER PUERTO RICO"
  440688,"RU","🇷🇺","VISA","DEBIT","BUSINESS","INTERNATIONAL BANK OF ST-PETERSBURG"
"""
import csv
import os
from typing import Optional

from app.core.logging import get_logger

logger = get_logger("modules.bin_lookup.csv_loader")

# Diccionario global en RAM: bin6 -> dict con info
_BIN_DB: dict[str, dict] = {}
_LOADED = False

# Mapeo de código de país a emoji bandera (fallback si el CSV tiene encoding roto)
def _country_to_flag(code: str) -> str:
    """Convierte código de país a emoji bandera."""
    if not code or len(code) != 2:
        return "🏴‍☠️"
    code = code.upper()
    return "".join(chr(0x1F1E0 + ord(c) - ord("A")) for c in code)


def _fix_emoji(text: str) -> str:
    """Intenta reparar emojis con encoding roto (latin1 leído como utf8)."""
    if not text:
        return ""
    try:
        # Si el texto tiene caracteres raros, intentar re-encodear
        return text.encode("latin1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return text


def load_bins_csv(csv_path: str) -> int:
    """
    Carga el CSV de BINs en el diccionario global en RAM.
    Retorna la cantidad de BINs cargados.
    """
    global _BIN_DB, _LOADED

    if not os.path.exists(csv_path):
        logger.warning(f"CSV de BINs no encontrado en: {csv_path}")
        return 0

    loaded = 0
    errors = 0

    try:
        # Intentar UTF-8 primero, luego latin-1 como fallback
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                with open(csv_path, encoding=encoding, errors="replace") as f:
                    reader = csv.reader(f)
                    for row in reader:
                        try:
                            if len(row) < 2:
                                continue

                            bin6 = str(row[0]).strip().zfill(6)
                            if not bin6.isdigit() or len(bin6) != 6:
                                continue

                            # Columnas: bin, country_code, flag, brand, type, level, bank
                            country_code = row[1].strip().strip('"') if len(row) > 1 else ""
                            flag_raw     = row[2].strip().strip('"') if len(row) > 2 else ""
                            brand        = row[3].strip().strip('"').upper() if len(row) > 3 else "N/A"
                            card_type    = row[4].strip().strip('"').upper() if len(row) > 4 else "N/A"
                            level        = row[5].strip().strip('"').upper() if len(row) > 5 else "N/A"
                            bank         = row[6].strip().strip('"').upper() if len(row) > 6 else "N/A"

                            # Intentar reparar emoji de bandera
                            flag = _fix_emoji(flag_raw) if flag_raw else _country_to_flag(country_code)
                            if not flag or len(flag) < 2:
                                flag = _country_to_flag(country_code)

                            # Nombre del país desde código
                            country_name = country_code if country_code else "N/A"

                            _BIN_DB[bin6] = {
                                "brand": brand or "N/A",
                                "type": card_type or "N/A",
                                "level": level or "N/A",
                                "bank": bank or "N/A",
                                "country_name": country_name,
                                "country_flag": flag,
                            }
                            loaded += 1

                        except Exception:
                            errors += 1
                            continue

                _LOADED = True
                logger.info(
                    f"✅ CSV de BINs cargado: {loaded:,} BINs en RAM "
                    f"(encoding={encoding}, errores={errors})"
                )
                return loaded

            except UnicodeDecodeError:
                continue

    except Exception as e:
        logger.error(f"Error fatal cargando CSV de BINs: {e}")

    return loaded


def lookup_bin_ram(bin6: str) -> Optional[dict]:
    """
    Busca un BIN en el diccionario RAM.
    Retorna None si no está cargado o no se encuentra.
    """
    if not _LOADED or not _BIN_DB:
        return None
    return _BIN_DB.get(bin6[:6])


def is_loaded() -> bool:
    return _LOADED and len(_BIN_DB) > 0


def total_bins() -> int:
    return len(_BIN_DB)
