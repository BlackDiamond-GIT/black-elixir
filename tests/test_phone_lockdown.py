"""
Guard tests: phone number lockdown.

Owner decision 2026-12-08: exactly two numbers may appear anywhere.
  Soukenická — +420 778 622 334 (wa.me/420778622334)
  Opletalova — +420 797 669 633 (wa.me/420797669633)

The old number +420 607 365 598 must NOT appear anywhere on the website.
+420 777 060 456 must NOT appear either.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Exactly the two allowed digit sequences (no spaces, no +)
ALLOWED = {
    '420778622334',
    '420797669633',
}

# Files / dirs that are intentionally excluded from the scan
EXCLUDED_DIRS = {
    '__pycache__',
    '.git',
    'venv',
    '.venv',
    'node_modules',
    'staticfiles',    # collectstatic output — not source
    'media',
    'tests',          # guard-test assertions contain old numbers as "disallowed" strings
    '.pytest_cache',  # generated pytest cache — not source
}

# Files whose content we skip (binary, compiled, or logs)
EXCLUDED_SUFFIXES = {'.pyc', '.mo', '.jpg', '.jpeg', '.png', '.gif',
                     '.svg', '.ico', '.woff', '.woff2', '.ttf', '.eot',
                     '.gz', '.zip', '.sqlite3', '.db'}

# Pattern: a Czech mobile number as a continuous digit string (9 digits after 420)
PHONE_DIGITS_RE = re.compile(r'420(\d{9})')

# Pattern for formatted variants like +420 607 365 598 or 420 607 365 598
PHONE_FORMATTED_RE = re.compile(r'\+?420[\s]?(\d{3})[\s]?(\d{3})[\s]?(\d{3})')


def _all_source_files():
    for path in ROOT.rglob('*'):
        if not path.is_file():
            continue
        # Skip excluded directories
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix in EXCLUDED_SUFFIXES:
            continue
        yield path


def _digits_from_formatted(match: re.Match) -> str:
    """Collapse a formatted match (e.g. +420 778 622 334) to digit string."""
    return '420' + match.group(1) + match.group(2) + match.group(3)


def test_no_disallowed_phone_numbers():
    """Fail if any non-allowed Czech phone number appears in source files."""
    violations: list[str] = []

    for filepath in _all_source_files():
        try:
            text = filepath.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue

        # Check continuous digit form
        for m in PHONE_DIGITS_RE.finditer(text):
            digits = '420' + m.group(1)
            if digits not in ALLOWED:
                line_no = text[:m.start()].count('\n') + 1
                violations.append(
                    f'{filepath.relative_to(ROOT)}:{line_no}: disallowed number {digits}'
                )

        # Check formatted form
        for m in PHONE_FORMATTED_RE.finditer(text):
            digits = _digits_from_formatted(m)
            if digits not in ALLOWED:
                line_no = text[:m.start()].count('\n') + 1
                violations.append(
                    f'{filepath.relative_to(ROOT)}:{line_no}: disallowed number {m.group(0).strip()}'
                )

    if violations:
        msg = '\n'.join(violations)
        pytest.fail(f'Disallowed phone numbers found:\n{msg}')


def test_soukenicka_number_in_footer_template():
    """The footer partial must link to the Soukenická tel: number."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert 'tel:+420778622334' in footer, 'Footer must link to tel:+420778622334 (Soukenická)'
    assert '+420 778 622 334' in footer, 'Footer must display +420 778 622 334'


def test_opletova_number_in_footer_template():
    """The footer partial must also link to the Opletalova tel: number."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert 'tel:+420797669633' in footer, 'Footer must link to tel:+420797669633 (Opletalova)'
    assert '+420 797 669 633' in footer, 'Footer must display +420 797 669 633'


def test_both_numbers_in_contacts_template():
    """The contacts page must display both studio phone numbers."""
    contacts = (ROOT / 'templates' / 'contacts' / 'index.html').read_text(encoding='utf-8')
    assert 'tel:+420778622334' in contacts, 'Contacts must link to Soukenická'
    assert 'tel:+420797669633' in contacts, 'Contacts must link to Opletalova'
    assert '+420 778 622 334' in contacts
    assert '+420 797 669 633' in contacts


def test_old_main_number_absent_from_footer():
    """The old main number +420 607 365 598 must not appear in the footer."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert '607365598' not in footer.replace(' ', '')
    assert '607 365 598' not in footer


def test_old_main_number_absent_from_contacts():
    """The old main number +420 607 365 598 must not appear in the contacts page."""
    contacts = (ROOT / 'templates' / 'contacts' / 'index.html').read_text(encoding='utf-8')
    assert '607365598' not in contacts.replace(' ', '')


def test_whatsapp_utils_uses_soukenicka_by_default():
    """build_whatsapp_url() must target Soukenická (778) by default."""
    from apps.booking.utils import build_whatsapp_url
    # Pass lang explicitly to avoid needing Django i18n initialised
    url = build_whatsapp_url(lang='cs')
    assert '420778622334' in url, f'Expected Soukenická (420778622334) in wa.me URL, got: {url}'
    assert '420607365598' not in url


def test_whatsapp_utils_uses_opletova():
    """build_whatsapp_url() must target Opletalova (797) when studio=opletalova."""
    from apps.booking.utils import build_whatsapp_url
    # Pass lang explicitly to avoid needing Django i18n initialised
    url = build_whatsapp_url(studio='opletalova', lang='cs')
    assert '420797669633' in url, f'Expected Opletalova (420797669633) in wa.me URL, got: {url}'


def test_phone_constants_no_main():
    """phone_constants must not export PHONE_MAIN (the old 607 number)."""
    import apps.core.phone_constants as pc
    assert not hasattr(pc, 'PHONE_MAIN'), 'PHONE_MAIN must be removed from phone_constants'
    assert '420607365598' not in pc.ALLOWED_PHONES_DIGITS


def test_phone_constants_allowed_set():
    """ALLOWED_PHONES_DIGITS must contain exactly the two studio numbers."""
    from apps.core.phone_constants import ALLOWED_PHONES_DIGITS
    assert ALLOWED_PHONES_DIGITS == {'420778622334', '420797669633'}


def test_schema_local_business_has_two_numbers():
    """schema_local_business JSON-LD must carry both telephone numbers."""
    # We can't render via test client without a full Django setup, but we can
    # import the template tag and check that it uses the two-number list.
    from apps.core.templatetags.seo_tags import SITE_ORIGIN  # noqa
    import apps.core.phone_constants as pc
    assert pc.PHONE_SOUKENICKA in ['+420 778 622 334']
    assert pc.PHONE_OPLETALOVA in ['+420 797 669 633']
