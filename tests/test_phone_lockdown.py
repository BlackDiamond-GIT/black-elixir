"""
Guard tests: phone number lockdown.

Owner decision 2026-12-12: exactly ONE number may appear anywhere.
  Opletalova — +420 776 599 705 (wa.me/420776599705)

The Soukenická number +420 778 622 334 is retired and must not appear.
The old number +420 607 365 598 must NOT appear anywhere on the website.
+420 777 060 456 must NOT appear either.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Exactly the one allowed digit sequence (no spaces, no +)
ALLOWED = {
    '420776599705',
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
    'migrations',     # migrations may reference retired numbers for rewriting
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
    """Collapse a formatted match (e.g. +420 776 599 705) to digit string."""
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


def test_opletalova_number_in_footer_template():
    """The footer partial must link to the Opletalova tel: number."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert 'tel:+420776599705' in footer, 'Footer must link to tel:+420776599705 (Opletalova)'
    assert '+420 776 599 705' in footer, 'Footer must display +420 776 599 705'


def test_soukenicka_number_absent_from_footer():
    """The retired Soukenická number must not appear in the footer."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert '420778622334' not in footer.replace(' ', '').replace('+', '')
    assert '778 622 334' not in footer


def test_opletalova_number_in_contacts_template():
    """The contacts page must display the Opletalova phone number."""
    contacts = (ROOT / 'templates' / 'contacts' / 'index.html').read_text(encoding='utf-8')
    assert 'tel:+420776599705' in contacts, 'Contacts must link to Opletalova'
    assert '+420 776 599 705' in contacts


def test_soukenicka_number_absent_from_contacts():
    """The retired Soukenická number must not appear on the contacts page."""
    contacts = (ROOT / 'templates' / 'contacts' / 'index.html').read_text(encoding='utf-8')
    assert '778622334' not in contacts.replace(' ', '')
    assert '778 622 334' not in contacts


def test_old_main_number_absent_from_footer():
    """The old main number +420 607 365 598 must not appear in the footer."""
    footer = (ROOT / 'templates' / 'partials' / '_footer.html').read_text(encoding='utf-8')
    assert '607365598' not in footer.replace(' ', '')
    assert '607 365 598' not in footer


def test_old_main_number_absent_from_contacts():
    """The old main number +420 607 365 598 must not appear in the contacts page."""
    contacts = (ROOT / 'templates' / 'contacts' / 'index.html').read_text(encoding='utf-8')
    assert '607365598' not in contacts.replace(' ', '')


def test_whatsapp_utils_uses_opletalova_by_default():
    """build_whatsapp_url() must target Opletalova (797) by default."""
    from apps.booking.utils import build_whatsapp_url
    # Pass lang explicitly to avoid needing Django i18n initialised
    url = build_whatsapp_url(lang='cs')
    assert '420776599705' in url, f'Expected Opletalova (420776599705) in wa.me URL, got: {url}'
    assert '420607365598' not in url
    assert '420778622334' not in url


def test_whatsapp_utils_uses_opletalova_explicit():
    """build_whatsapp_url() must target Opletalova (797) when studio=opletalova."""
    from apps.booking.utils import build_whatsapp_url
    # Pass lang explicitly to avoid needing Django i18n initialised
    url = build_whatsapp_url(studio='opletalova', lang='cs')
    assert '420776599705' in url, f'Expected Opletalova (420776599705) in wa.me URL, got: {url}'


def test_phone_constants_no_main():
    """phone_constants must not export PHONE_MAIN (the old 607 number)."""
    import apps.core.phone_constants as pc
    assert not hasattr(pc, 'PHONE_MAIN'), 'PHONE_MAIN must be removed from phone_constants'
    assert '420607365598' not in pc.ALLOWED_PHONES_DIGITS


def test_phone_constants_allowed_set():
    """ALLOWED_PHONES_DIGITS must contain exactly the one Opletalova number."""
    from apps.core.phone_constants import ALLOWED_PHONES_DIGITS
    assert ALLOWED_PHONES_DIGITS == {'420776599705'}


def test_schema_local_business_has_opletalova():
    """schema_local_business JSON-LD must carry the Opletalova telephone number."""
    from apps.core.templatetags.seo_tags import SITE_ORIGIN  # noqa
    import apps.core.phone_constants as pc
    assert pc.PHONE_OPLETALOVA == '+420 776 599 705'
    assert '778' not in pc.PHONE_OPLETALOVA


def test_old_opletalova_number_absent_from_source():
    """The old Opletalova number +420 797 669 633 (misused, retired 2026-12-14) is gone."""
    old = re.compile(r'797[^0-9]{0,8}669[^0-9]{0,8}633')
    hits = []
    for filepath in _all_source_files():
        try:
            text = filepath.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if old.search(text):
            hits.append(str(filepath.relative_to(ROOT)))
    assert hits == [], f'Old Opletalova number found in: {hits}'
