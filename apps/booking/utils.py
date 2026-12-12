"""WhatsApp URL builder utility."""

from __future__ import annotations

import urllib.parse

from django.utils.translation import get_language

from apps.core.phone_constants import STUDIOS_BY_KEY, PHONE_OPLETALOVA_WA


def build_whatsapp_url(
    masseuse_name: str = '',
    service_name: str = '',
    duration: str = '',
    lang: str | None = None,
    studio: str = 'opletalova',
) -> str:
    """Build wa.me URL with pre-filled booking message.

    studio: 'opletalova' (default, Opletalova) — only studio from 2026-12-12.
    Numbers are hard-coded per owner decision 2026-12-08; must not read from
    settings/env/DB/hub API.
    """
    studio_data = STUDIOS_BY_KEY.get(studio)
    # If unknown studio key fall back to Opletalova (the site's only studio)
    number = studio_data['wa'] if studio_data else PHONE_OPLETALOVA_WA

    if not lang:
        lang = get_language() or 'cs'

    parts = []
    if masseuse_name:
        parts.append(f'Masseuse: {masseuse_name}')
    if service_name:
        parts.append(f'Service: {service_name}')
    if duration:
        parts.append(f'Duration: {duration} min')

    if parts:
        if lang == 'cs':
            message = 'Dobrý den, rád/a bych zarezervoval/a:\n' + '\n'.join(parts)
        elif lang == 'ru':
            message = 'Здравствуйте, хочу записаться:\n' + '\n'.join(parts)
        elif lang == 'uk':
            message = 'Добрий день, хочу записатися:\n' + '\n'.join(parts)
        else:
            message = 'Hello, I would like to book:\n' + '\n'.join(parts)
    else:
        message = ''

    encoded = urllib.parse.quote(message)
    return f'https://wa.me/{number}?text={encoded}'
