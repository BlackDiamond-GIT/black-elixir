"""
Middleware phone-scrub tests: PhoneScrubMiddleware uses phone_scrub.scrub_phones
(a whitelist — ANY Czech number other than the Opletalova studio is rewritten).

Covers:
 - Foreign number in tel: href → rewritten to Opletalova, status unchanged
 - Foreign number in wa.me href → rewritten
 - Foreign number in visible text → rewritten (same notation)
 - Unrelated Czech number (+420 731 234 567) is also rewritten (whitelist, not blacklist)
 - Digit runs that must NOT be matched: image URLs, long IDs, prices "1 420 Kč"
 - Allowed number is passed through unchanged
 - Admin path is not touched
 - Exception inside scrub returns original response
"""
from __future__ import annotations
import pytest

from django.test import RequestFactory

from apps.core.middleware import PhoneScrubMiddleware
from apps.core.phone_constants import (
    PHONE_OPLETALOVA_TEL,   # tel:+420776599705
    PHONE_OPLETALOVA_WA,    # 420776599705
    PHONE_OPLETALOVA,       # +420 776 599 705
    ALLOWED_NATIONALS,
)
from apps.core.phone_scrub import foreign_phones


def _make_response(html: str, status: int = 200, content_type: str = "text/html; charset=utf-8"):
    from django.http import HttpResponse
    return HttpResponse(html, status=status, content_type=content_type)


def _scrub(path: str, html: str, status: int = 200):
    factory = RequestFactory()
    request = factory.get(path)
    middleware = PhoneScrubMiddleware(get_response=lambda r: _make_response(html, status))
    return middleware(request)


def test_foreign_tel_href_replaced():
    """A foreign tel: href is rewritten to Opletalova; status not changed."""
    resp = _scrub("/test/", '<a href="tel:+420607365598">Call us</a>')
    body = resp.content.decode()
    assert resp.status_code == 200
    assert "tel:+420607365598" not in body
    assert PHONE_OPLETALOVA_TEL in body
    assert "Call us" in body
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_foreign_wa_me_href_replaced():
    """A foreign wa.me link is rewritten."""
    resp = _scrub("/test/", '<a href="https://wa.me/420607365598?text=hello">WA</a>')
    body = resp.content.decode()
    assert "420607365598" not in body
    assert PHONE_OPLETALOVA_WA in body
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_foreign_text_number_replaced():
    """A foreign number in visible text is replaced (same notation)."""
    resp = _scrub("/test/", "<p>Volejte: +420 607 365 598 kdykoliv.</p>")
    body = resp.content.decode()
    assert "607 365 598" not in body
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_unrelated_czech_number_replaced():
    """An unrelated Czech number (+420 731 234 567) is also rewritten (whitelist, not blacklist)."""
    resp = _scrub("/test/", "<p>Call +420 731 234 567 or wa.me/420731234567</p>")
    body = resp.content.decode()
    assert "731 234 567" not in body
    assert "731234567" not in body
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_combined_tel_and_text():
    """Page with tel: href AND inline text both get rewritten; status unchanged."""
    html = (
        '<a href="tel:+420607365598">+420 607 365 598</a>'
        '<p>WhatsApp: <a href="https://wa.me/420607365598">chat</a></p>'
    )
    resp = _scrub("/contacts/", html)
    body = resp.content.decode()
    assert resp.status_code == 200
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_allowed_number_unchanged():
    """The Opletalova number must pass through completely unmodified."""
    html = (
        '<a href="tel:+420776599705">+420 776 599 705</a>'
        '<a href="https://wa.me/420776599705">WA Opletalova</a>'
        '<p>+420 776 599 705</p>'
    )
    resp = _scrub("/", html)
    body = resp.content.decode()
    assert body == html
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()


def test_image_url_digit_run_not_matched():
    """Digit runs in image/CDN URLs must NOT be rewritten."""
    html = '<img src="https://images.example.com/v1420123456789/photo.webp">'
    resp = _scrub("/", html)
    assert resp.content.decode() == html


def test_id_attribute_digit_run_not_matched():
    """Long digit IDs in HTML attributes must NOT be rewritten."""
    html = '<div id="420111222333444" data-src="420111222333444">x</div>'
    resp = _scrub("/", html)
    assert resp.content.decode() == html


def test_price_czk_not_matched():
    """A price like '1 420 Kč' must NOT be treated as a phone number."""
    html = "<p>Cena: 1 420 Kč za 60 minut</p>"
    resp = _scrub("/", html)
    assert resp.content.decode() == html


def test_hash_digit_run_not_matched():
    """A hash or timestamp like '1420123456' must NOT be matched."""
    html = '<span data-ts="1420123456">x</span>'
    resp = _scrub("/", html)
    assert resp.content.decode() == html


def test_admin_path_not_touched():
    """Admin responses are skipped entirely."""
    html = "<html><body>admin +420 607 365 598</body></html>"
    factory = RequestFactory()
    request = factory.get("/admin/")
    middleware = PhoneScrubMiddleware(get_response=lambda r: _make_response(html))
    resp = middleware(request)
    assert resp.content.decode() == html


def test_exception_in_scrub_returns_original():
    """If the scrub raises, the original response is returned unchanged."""
    original_html = "<p>+420 607 365 598</p>"

    factory = RequestFactory()
    request = factory.get("/test/")
    response = _make_response(original_html)

    mw = PhoneScrubMiddleware(get_response=lambda r: response)

    # Monkey-patch _scrub to raise
    original_scrub = mw._scrub
    def _bad_scrub(req, resp):
        raise RuntimeError("simulated error")
    mw._scrub = _bad_scrub

    result = mw(request)
    assert result.content.decode() == original_html


def test_content_length_updated_after_rewrite():
    """Content-Length header is updated when content is rewritten."""
    html = "<p>+420 607 365 598</p>"
    factory = RequestFactory()
    request = factory.get("/test/")
    response = _make_response(html)
    response["Content-Length"] = str(len(html.encode()))
    middleware = PhoneScrubMiddleware(get_response=lambda r: response)
    result = middleware(request)
    body = result.content.decode()
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()
    if result.has_header("Content-Length"):
        assert result["Content-Length"] == str(len(result.content))


def test_old_opletalova_number_replaced():
    """The old Opletalova number (misused, retired 2026-12-14) is foreign in every notation."""
    html = (
        '<a href="tel:+420797669633">+420 797 669 633</a>'
        '<a href="https://wa.me/420797669633?text=x">WA</a>'
        '<p>797-669-633</p>'
    )
    resp = _scrub("/", html)
    body = resp.content.decode()
    assert "797669633" not in body.replace(" ", "").replace("-", "")
    assert PHONE_OPLETALOVA_TEL in body
    assert foreign_phones(body, ALLOWED_NATIONALS) == set()
