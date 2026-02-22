"""
Parser de tarjetas de crédito con soporte para múltiples formatos.
"""
import re


def parse_cc(text: str) -> dict | None:
    """
    Extrae CC|MES|AÑO|CVV de un texto.
    Soporta separadores: | : / - espacio
    Soporta años de 2 y 4 dígitos.
    """
    # Limpiar el texto del comando
    text = text.strip()
    # Remover el comando si está presente
    text = re.sub(r"^/\w+\s*", "", text).strip()

    pattern = r"(\d{13,19})[\s|:\/\-](\d{1,2})[\s|:\/\-](\d{2,4})[\s|:\/\-](\d{3,4})"
    match = re.search(pattern, text)
    if not match:
        return None

    cc, month, year, cvv = match.groups()

    # Normalizar mes a 2 dígitos
    month = month.zfill(2)
    if not (1 <= int(month) <= 12):
        return None

    # Normalizar año
    if len(year) == 4:
        year_short = year[2:]
        year_full = year
    elif len(year) == 2:
        year_short = year
        year_full = f"20{year}"
    else:
        return None

    return {
        "cc": cc,
        "month": month,
        "year": year_short,
        "year_full": year_full,
        "cvv": cvv,
        "full": f"{cc}|{month}|{year_short}|{cvv}",
        "bin": cc[:6],
    }
