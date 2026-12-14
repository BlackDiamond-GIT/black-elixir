"""
Phone number constants — single source of truth.

Owner decision 2026-12-12: exactly ONE number may appear anywhere — Opletalova.
Since 2026-12-14 it is +420 776 599 705 (phone and WhatsApp); the old Opletalova
number was misused and must not appear anywhere. The second studio number is
retired (owner decision).
Numbers are hard-coded here; they must NOT come from DB/admin/env/hub API.

Usage:
    from apps.core.phone_constants import (
        PHONE_OPLETALOVA, PHONE_OPLETALOVA_TEL, PHONE_OPLETALOVA_WA,
        STUDIOS, STUDIOS_INFO, STUDIOS_BY_KEY,
        ALLOWED_NATIONALS, FIRST_NATIONAL,
    )
"""

# ---------------------------------------------------------------------------
# Studio definitions — one source, one studio
#
# STUDIOS: sequence of (street label, national nine-digit number) used by
#          phone_scrub.rewrite_content / scrub_phones. Order = site display order.
# STUDIOS_INFO: list of dicts with extra fields used by views and templates.
# ---------------------------------------------------------------------------

# (street label, national 9-digit number) — only Opletalova from 2026-12-12
STUDIOS: tuple[tuple[str, str], ...] = (
    ("Opletalova", "776599705"),
)

ALLOWED_NATIONALS: frozenset[str] = frozenset(n for _label, n in STUDIOS)
FIRST_NATIONAL: str = STUDIOS[0][1]  # 776599705 (Opletalova)


# Helper functions — derive every formatted variant from a nine-digit national number
def phone_display(n: str) -> str:
    """'+420 776 599 705'"""
    return f"+420 {n[:3]} {n[3:6]} {n[6:]}"


def phone_tel(n: str) -> str:
    """'tel:+420776599705'"""
    return f"tel:+420{n}"


def phone_wa(n: str) -> str:
    """'420776599705' (wa.me path)"""
    return f"420{n}"


def phone_wa_url(n: str) -> str:
    """'https://wa.me/420776599705'"""
    return f"https://wa.me/420{n}"


# ---------------------------------------------------------------------------
# Named constants (built from STUDIOS via helpers — no literal retyped)
# ---------------------------------------------------------------------------
_OPL = STUDIOS[0][1]  # 776599705

PHONE_OPLETALOVA = phone_display(_OPL)          # +420 776 599 705
PHONE_OPLETALOVA_TEL = phone_tel(_OPL)          # tel:+420776599705
PHONE_OPLETALOVA_WA = phone_wa(_OPL)            # 420776599705
PHONE_OPLETALOVA_WA_URL = phone_wa_url(_OPL)    # https://wa.me/420776599705

# Backward-compat aliases — second studio retired 2026-12-12, aliases point to Opletalova
PHONE_SOUKENICKA = PHONE_OPLETALOVA
PHONE_SOUKENICKA_TEL = PHONE_OPLETALOVA_TEL
PHONE_SOUKENICKA_WA = PHONE_OPLETALOVA_WA
PHONE_SOUKENICKA_WA_URL = PHONE_OPLETALOVA_WA_URL

# ---------------------------------------------------------------------------
# STUDIOS_INFO: list of dicts used by views (redirect_views) and templates.
# Built from STUDIOS so the numbers are never retyped.
# Key = ASCII-lowercase street name with diacritics stripped.
# ---------------------------------------------------------------------------
_STUDIO_KEYS = {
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

# Legacy alias
STUDIOS_LIST = STUDIOS_INFO  # explicit alias

# Legacy alias for tests that import ALLOWED_PHONES_DIGITS
# (the canonical set for middleware/scrub is ALLOWED_NATIONALS, 9-digit form)
ALLOWED_PHONES_DIGITS: frozenset[str] = frozenset(
    f"420{n}" for n in ALLOWED_NATIONALS  # prefixed 12-digit: 420776599705
)

# ---------------------------------------------------------------------------
# Removed in 2026-12-08: PHONE_MAIN (the 607-series number) is now reserved
# for Facebook/Instagram ads only and must NOT appear on the website.
# Removed in 2026-12-12: second studio retired; only Opletalova remains.
# Changed in 2026-12-14: Opletalova has a new number, +420 776 599 705; the old one
# was misused and is retired like every other number.
# ---------------------------------------------------------------------------
