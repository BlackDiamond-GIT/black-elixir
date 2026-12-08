"""Project middleware."""

import logging

from django.utils import translation

from .phone_constants import ALLOWED_NATIONALS, FIRST_NATIONAL
from .phone_scrub import scrub_phones

logger = logging.getLogger(__name__)


class PhoneScrubMiddleware:
    """Runtime net: only the two studio numbers may reach a public response.

    Rewrites, never blocks: a foreign number becomes the site's first studio
    number in the same notation and the page is served with its status.
    """

    _SKIP_PREFIXES = ("/admin/", "/static/", "/media/")
    _CONTENT_TYPES = frozenset({
        "text/html", "application/xhtml+xml", "text/plain",
        "application/json", "application/ld+json", "text/xml", "application/xml",
    })

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            return self._scrub(request, response)
        except Exception:  # the net must never break a page
            logger.exception("phone scrub failed on %s", request.path)
            return response

    def _scrub(self, request, response):
        if getattr(response, "streaming", False) or request.path.startswith(self._SKIP_PREFIXES):
            return response
        content_type = response.get("Content-Type", "").split(";")[0].strip().lower()
        if content_type not in self._CONTENT_TYPES:
            return response
        charset = response.charset or "utf-8"
        text = response.content.decode(charset)
        replaced = []
        clean = scrub_phones(
            text, allowed=ALLOWED_NATIONALS, fallback=FIRST_NATIONAL,
            on_replace=lambda old, new: replaced.append(old),
        )
        if replaced:
            logger.warning("foreign phone %s rewritten on %s", sorted(set(replaced)), request.path)
            response.content = clean.encode(charset)
            if response.has_header("Content-Length"):
                response["Content-Length"] = str(len(response.content))
            if response.has_header("ETag"):
                del response["ETag"]
        return response


# ---------------------------------------------------------------------------
# Admin locale middleware
# ---------------------------------------------------------------------------

_ADMIN_LANG_COOKIE = 'admin_lang'
_ALLOWED_ADMIN_LANGS = frozenset(('uk', 'en'))


class AdminLocaleMiddleware:
    """Force Ukrainian (or English via cookie) for Django admin routes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_request(self, request):
        if not request.path.startswith('/admin/'):
            return
        lang = request.COOKIES.get(_ADMIN_LANG_COOKIE, 'uk')
        if lang not in _ALLOWED_ADMIN_LANGS:
            lang = 'uk'
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
