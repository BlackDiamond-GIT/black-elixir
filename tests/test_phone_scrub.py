"""Tests for phone_scrub (pure Python, run with pytest from this folder)."""

import pytest

from apps.core.phone_scrub import (
    foreign_phones,
    national_number,
    rewrite_content,
    scrub_phones,
)

OPL = "797669633"
SOU = "778622334"
ALLOWED = {OPL, SOU}
STUDIOS = (("Opletalova", OPL), ("Soukenická", SOU))
NBSP = " "


def scrub(text):
    return scrub_phones(text, allowed=ALLOWED, fallback=OPL)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("+420 797 669 633", OPL),
        ("00420797669633", OPL),
        ("420797669633", OPL),
        ("797 669 633", OPL),
        ("tel:+420778622334", SOU),
        ("", ""),
        (None, ""),
        ("12345", ""),
    ],
)
def test_national_number(value, expected):
    assert national_number(value) == expected


@pytest.mark.parametrize(
    "foreign, expected",
    [
        ("+420 607 365 598", "+420 797 669 633"),
        ("+420607365598", "+420797669633"),
        ("00420 607 365 598", "00420 797 669 633"),
        ("607 365 598", "797 669 633"),
        ("607.365.598", "797.669.633"),
        ("607-365-598", "797-669-633"),
        (f"+420{NBSP}607{NBSP}365{NBSP}598", f"+420{NBSP}797{NBSP}669{NBSP}633"),
        ("+420&nbsp;607&nbsp;365&nbsp;598", "+420&nbsp;797&nbsp;669&nbsp;633"),
        ("+420 777 060 456", "+420 797 669 633"),
        ('href="tel:+420607365598"', 'href="tel:+420797669633"'),
        ('href="tel:607365598"', 'href="tel:797669633"'),
        ('href="tel:420607365598"', 'href="tel:420797669633"'),
        ('href="https://wa.me/420607365598?text=Dobr%C3%BD"', 'href="https://wa.me/420797669633?text=Dobr%C3%BD"'),
        ("https://api.whatsapp.com/send?phone=420607365598&text=a", "https://api.whatsapp.com/send?phone=420797669633&text=a"),
        ('"telephone": "+420607365598"', '"telephone": "+420797669633"'),
        ("Volejte +420 607 365 598.", "Volejte +420 797 669 633."),
        ("(+420 607 365 598)", "(+420 797 669 633)"),
    ],
)
def test_foreign_number_is_replaced_in_same_notation(foreign, expected):
    assert scrub(foreign) == expected


@pytest.mark.parametrize(
    "text",
    [
        "+420 797 669 633",
        "+420 778 622 334",
        'href="tel:+420778622334"',
        "https://wa.me/420797669633?text=x",
        "778 622 334",
    ],
)
def test_allowed_numbers_are_kept(text):
    assert scrub(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "https://res.cloudinary.com/x/image/upload/v1712345678/a.jpg",
        "v1420123456789",
        "id=420111222333444",
        "cena 1 420 Kč",
        "1 234 567 890 Kč",
        "14.420607365598",
        "photo-607365598.jpg",
        "607365598",  # nine bare digits outside a phone context: an ID
        "<div id=\"m607365598\">",
        "data-id=\"607365598\"",
        "IČO 12345678, DIČ CZ12345678",
        "2026-12-08 13:05:59",
        "GTM-KSKSGNL8 G-1234567890",
        "",
    ],
)
def test_non_phones_are_untouched(text):
    assert scrub(text) == text
    assert foreign_phones(text, ALLOWED) == set()


def test_scrub_reports_replacements_and_handles_empty():
    seen = []
    out = scrub_phones(
        "a +420 607 365 598 b tel:+420777060456",
        allowed=ALLOWED,
        fallback=SOU,
        on_replace=lambda old, new: seen.append((old, new)),
    )
    assert out == "a +420 778 622 334 b tel:+420778622334"
    assert seen == [("+420 607 365 598", "+420 778 622 334"), ("+420777060456", "+420778622334")]
    assert scrub_phones("", allowed=ALLOWED, fallback=OPL) == ""
    assert scrub_phones(None, allowed=ALLOWED, fallback=OPL) is None


def test_foreign_phones_lists_only_foreign():
    html = (
        '<a href="tel:+420797669633">+420 797 669 633</a> <a href="https://wa.me/420607365598">WA</a>'
        " +420 777 060 456 v1712345678"
    )
    assert foreign_phones(html, ALLOWED) == {"607365598", "777060456"}
    assert foreign_phones(None, ALLOWED) == set()


def test_rewrite_tel_link_becomes_one_link_per_studio():
    src = '<p>Volejte <a href="tel:+420607365598" class="x">+420 607 365 598</a> kdykoli.</p>'
    assert rewrite_content(src, studios=STUDIOS) == (
        '<p>Volejte <a href="tel:+420797669633" class="x">+420 797 669 633</a> (Opletalova) / '
        '<a href="tel:+420778622334" class="x">+420 778 622 334</a> (Soukenická) kdykoli.</p>'
    )


def test_rewrite_whatsapp_link_keeps_text_and_query():
    src = '<a rel="noopener" href="https://wa.me/420607365598?text=Dobr%C3%BD%20den">WhatsApp</a>'
    assert rewrite_content(src, studios=STUDIOS) == (
        '<a rel="noopener" href="https://wa.me/420797669633?text=Dobr%C3%BD%20den">WhatsApp</a> (Opletalova) / '
        '<a rel="noopener" href="https://wa.me/420778622334?text=Dobr%C3%BD%20den">WhatsApp</a> (Soukenická)'
    )


def test_rewrite_bare_number_names_both_studios():
    assert rewrite_content("Rezervace na +420 607 365 598.", studios=STUDIOS) == (
        "Rezervace na +420 797 669 633 (Opletalova) / +420 778 622 334 (Soukenická)."
    )
    assert rewrite_content("tel. 607 365 598", studios=STUDIOS) == (
        "tel. 797 669 633 (Opletalova) / 778 622 334 (Soukenická)"
    )


def test_rewrite_respects_site_order():
    reverse = (("Soukenická", SOU), ("Opletalova", OPL))
    assert rewrite_content("+420 607 365 598", studios=reverse) == (
        "+420 778 622 334 (Soukenická) / +420 797 669 633 (Opletalova)"
    )


def test_rewrite_other_link_target_falls_back_to_first():
    src = '<area href="tel:+420607365598">'
    assert rewrite_content(src, studios=STUDIOS) == '<area href="tel:+420797669633">'


def test_rewrite_is_idempotent_and_leaves_clean_text_alone():
    src = (
        '<p><a href="tel:+420607365598">+420 607 365 598</a>, WhatsApp '
        '<a href="https://wa.me/420607365598">zde</a>, nebo 607 365 598.</p>'
    )
    once = rewrite_content(src, studios=STUDIOS)
    assert foreign_phones(once, ALLOWED) == set()
    assert rewrite_content(once, studios=STUDIOS) is once
    clean = '<a href="tel:+420797669633">+420 797 669 633</a> a v1712345678'
    assert rewrite_content(clean, studios=STUDIOS) is clean
    assert rewrite_content("", studios=STUDIOS) == ""
    assert rewrite_content(None, studios=STUDIOS) is None


def test_rewrite_link_to_allowed_number_is_not_split():
    src = '<a href="tel:+420778622334">Soukenická</a> a jinak +420 607 365 598'
    assert rewrite_content(src, studios=STUDIOS) == (
        '<a href="tel:+420778622334">Soukenická</a> a jinak '
        "+420 797 669 633 (Opletalova) / +420 778 622 334 (Soukenická)"
    )


def test_rewrite_two_links_in_one_paragraph_are_split_separately():
    src = '<a href="tel:+420607365598">A</a> text <a href="tel:+420777060456">B</a>'
    assert rewrite_content(src, studios=STUDIOS) == (
        '<a href="tel:+420797669633">A</a> (Opletalova) / <a href="tel:+420778622334">A</a> (Soukenická)'
        " text "
        '<a href="tel:+420797669633">B</a> (Opletalova) / <a href="tel:+420778622334">B</a> (Soukenická)'
    )
