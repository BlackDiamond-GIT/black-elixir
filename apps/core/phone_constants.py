"""
Phone number constants — single source of truth.

Owner decision 2026-12-08: exactly two numbers may appear anywhere.
Numbers are hard-coded here; they must NOT come from DB/admin/env/hub API.

Usage:
    from apps.core.phone_constants import (
        PHONE_SOUKENICKA, PHONE_SOUKENICKA_TEL, PHONE_SOUKENICKA_WA,
        PHONE_OPLETALOVA, PHONE_OPLETALOVA_TEL, PHONE_OPLETALOVA_WA,
        STUDIOS, STUDIOS_INFO, STUDIOS_BY_KEY,
        ALLOWED_NATIONALS, FIRST_NATIONAL,
    )
"""

# ---------------------------------------------------------------------------
# Studio definitions — one source, two forms
#
# STUDIOS: sequence of (street label, national nine-digit number) used by
#          phone_scrub.rewrite_content / scrub_phones. Order = site display order.
# STUDIOS_INFO: list of dicts with extra fields used by views and templates.
# ---------------------------------------------------------------------------

# (street label, national 9-digit number) — Soukenická first on this site
STUDIOS: tuple[tuple[str, str], ...] = (
    ("Soukenická", "778622334"),
    ("Opletalova", "797669633"),
)

ALLOWED_NATIONALS: frozenset[str] = frozenset(n for _label, n in STUDIOS)
FIRST_NATIONAL: str = STUDIOS[0][1]  # 778622334 (Soukenická)


# Helper functions — derive every formatted variant from a nine-digit national number
def phone_display(n: str) -> str:
    """'+420 778 622 334'"""
    return f"+420 {n[:3]} {n[3:6]} {n[6:]}"


def phone_tel(n: str) -> str:
    """'tel:+420778622334'"""
    return f"tel:+420{n}"


def phone_wa(n: str) -> str:
    """'420778622334' (wa.me path)"""
    return f"420{n}"


def phone_wa_url(n: str) -> str:
    """'https://wa.me/420778622334'"""
    return f"https://wa.me/420{n}"


# ---------------------------------------------------------------------------
# Named constants (built from STUDIOS via helpers — no literal retyped)
# ---------------------------------------------------------------------------
_SOU = STUDIOS[0][1]  # 778622334
_OPL = STUDIOS[1][1]  # 797669633

PHONE_SOUKENICKA = phone_display(_SOU)          # +420 778 622 334
PHONE_SOUKENICKA_TEL = phone_tel(_SOU)          # tel:+420778622334
PHONE_SOUKENICKA_WA = phone_wa(_SOU)            # 420778622334
PHONE_SOUKENICKA_WA_URL = phone_wa_url(_SOU)    # https://wa.me/420778622334

PHONE_OPLETALOVA = phone_display(_OPL)          # +420 797 669 633
PHONE_OPLETALOVA_TEL = phone_tel(_OPL)          # tel:+420797669633
PHONE_OPLETALOVA_WA = phone_wa(_OPL)            # 420797669633
PHONE_OPLETALOVA_WA_URL = phone_wa_url(_OPL)    # https://wa.me/420797669633

# ---------------------------------------------------------------------------
# STUDIOS_INFO: list of dicts used by views (redirect_views) and templates.
# Built from STUDIOS so the numbers are never retyped.
# Key = ASCII-lowercase street name with diacritics stripped.
# ---------------------------------------------------------------------------
_STUDIO_KEYS = {
    "Soukenická": "soukenicka",
    "Opletalova": "opletalova",
}

STUDIOS_INFO = [
    {
        'key': _STUDIO_KEYS[label],
        'street': label,
        'phone': phone_display(n),
        'tel': phone_tel(n),
        'wa': phone_wa(n),
        'wa_url': phone_wa_url(n),
    }
    for label, n in STUDIOS
]

# Studio lookup by key
STUDIOS_BY_KEY = {s['key']: s for s in STUDIOS_INFO}

# Legacy alias: views/templates import STUDIOS expecting the dict list
# (kept for backward compatibility — redirect_views.py uses `for s in STUDIOS`)
# New code should use STUDIOS (tuple) for phone_scrub or STUDIOS_INFO for dicts.
STUDIOS_LIST = STUDIOS_INFO  # explicit alias

# Legacy alias for tests that import ALLOWED_PHONES_DIGITS
# (the canonical set for middleware/scrub is ALLOWED_NATIONALS, 9-digit form)
ALLOWED_PHONES_DIGITS: frozenset[str] = frozenset(
    f"420{n}" for n in ALLOWED_NATIONALS  # prefixed 12-digit: 420778622334, 420797669633
)

# ---------------------------------------------------------------------------
# Removed in 2026-12-08: PHONE_MAIN (the 607-series number) is now reserved
# for Facebook/Instagram ads only and must NOT appear on the website.
# ---------------------------------------------------------------------------
