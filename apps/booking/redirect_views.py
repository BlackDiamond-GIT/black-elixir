"""Booking redirect views with click logging."""

from __future__ import annotations

from urllib.parse import urlencode

from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.utils.translation import get_language

from apps.masseurs.models import Masseuse
from apps.services.models import MassageType
from apps.core.phone_constants import STUDIOS_INFO

from .click_tracking import log_booking_click
from .utils import build_whatsapp_url

VALID_STUDIOS = {'soukenicka', 'opletalova'}


def _parse_duration(raw: str) -> int | None:
    value = (raw or '').strip()
    if not value.isdigit():
        return None
    return int(value)


def _booking_out_response(
    request: HttpRequest,
    *,
    placement: str,
    masseuse_slug: str = '',
    service_slug: str = '',
    duration_raw: str = '',
    studio: str = '',
) -> HttpResponseRedirect:
    masseuse_name = ''
    if masseuse_slug:
        masseuse = get_object_or_404(Masseuse, slug=masseuse_slug, is_active=True)
        masseuse_name = masseuse.name

    service_name = ''
    if service_slug:
        service = MassageType.objects.filter(slug=service_slug, is_active=True).first()
        if service:
            service_name = getattr(service, f'name_{get_language() or "cs"}', service.name_cs)

    log_booking_click(
        request,
        channel='whatsapp',
        placement=placement,
        masseuse_slug=masseuse_slug,
        service_slug=service_slug,
        duration_min=_parse_duration(duration_raw),
    )

    url = build_whatsapp_url(
        masseuse_name=masseuse_name,
        service_name=service_name,
        duration=duration_raw,
        lang=get_language() or 'cs',
        studio=studio or 'soukenicka',
    )
    return HttpResponseRedirect(url)


def booking_out(request: HttpRequest) -> HttpResponseRedirect:
    studio = (request.GET.get('studio') or '').strip()
    if studio not in VALID_STUDIOS:
        studio = 'soukenicka'
    return _booking_out_response(
        request,
        placement=request.GET.get('placement', 'unknown'),
        masseuse_slug=(request.GET.get('masseuse') or '').strip(),
        service_slug=(request.GET.get('service') or '').strip(),
        duration_raw=request.GET.get('duration', ''),
        studio=studio,
    )


def whatsapp_redirect(request: HttpRequest, slug: str | None = None) -> HttpResponseRedirect:
    studio = (request.GET.get('studio') or '').strip()
    if studio not in VALID_STUDIOS:
        studio = 'soukenicka'
    return _booking_out_response(
        request,
        placement=request.GET.get('placement', 'unknown'),
        masseuse_slug=(slug or '').strip(),
        service_slug=(request.GET.get('service') or '').strip(),
        duration_raw=request.GET.get('duration', ''),
        studio=studio,
    )


def whatsapp_general(request: HttpRequest):
    """Studio chooser: show chooser page or redirect directly when studio is given."""
    studio = (request.GET.get('studio') or '').strip()
    if studio in VALID_STUDIOS:
        return _booking_out_response(
            request,
            placement=request.GET.get('placement', 'unknown'),
            masseuse_slug=(request.GET.get('masseuse') or '').strip(),
            service_slug=(request.GET.get('service') or '').strip(),
            duration_raw=request.GET.get('duration', ''),
            studio=studio,
        )
    # No studio chosen — render the chooser page (works without JS)
    placement = request.GET.get('placement', 'chooser')
    masseuse = (request.GET.get('masseuse') or '').strip()
    service = (request.GET.get('service') or '').strip()
    duration = request.GET.get('duration', '')

    # Forward the booking parameters with the chosen studio appended.
    params = {
        key: value
        for key, value in (
            ('placement', placement),
            ('masseuse', masseuse),
            ('service', service),
            ('duration', duration),
        )
        if value
    }
    studios_with_urls = [
        {**s, 'chooser_url': f"{request.path}?{urlencode({**params, 'studio': s['key']})}"}
        for s in STUDIOS_INFO
    ]

    return render(request, 'booking/studio_chooser.html', {
        'studios': studios_with_urls,
    })
