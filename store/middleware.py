"""Lightweight, privacy-conscious visitor tracking.

Logs at most one PageVisit row per (session, page) every ``DEDUPE_WINDOW``,
so repeated reloads or a bot hammering a page cannot inflate the numbers or
flood the database. Everything here is best-effort: an exception in tracking
must never turn into a broken page, so all of it is wrapped and logged
rather than allowed to propagate.
"""

import logging
import uuid
from urllib.parse import urlparse

from django.utils import timezone

from . import geo
from .models import PageVisit

logger = logging.getLogger(__name__)

# Paths (or prefixes) that are never counted as a "visit": the dashboard and
# admin (staff activity, not customer traffic), static/media, and the
# JSON/webhook endpoints the cart and payment gateway call in the background.
_SKIP_PREFIXES = (
    "/admin/",
    "/dashboard/",
    "/static/",
    "/media/",
    "/m/",  # pictures uploaded from the dashboard
    "/supplements/api/",  # type-ahead and card fragments, not page views
    "/supplements/quick/",
    "/robots.txt",
    "/sitemap.xml",
    "/llms",
    "/feeds/",
)

# Crawlers and link-preview bots. They do not keep cookies, so each request
# would create a brand-new session row *and* a PageVisit row: wasted writes
# that also inflate the visitor numbers on the dashboard.
_BOT_HINTS = (
    "bot", "crawler", "spider", "slurp", "facebookexternalhit", "whatsapp",
    "preview", "headless", "lighthouse", "pingdom", "uptime", "monitor",
    "gptbot", "claude", "perplexity", "bytespider", "petalbot", "ahrefs", "semrush",
)
_SKIP_SUFFIXES = (
    "/webhook/",
    "/webhook_json/",
)

# How often the same browser session can register a new visit to the same
# path. Keeps a person reloading the page, or double-navigating, from being
# counted twice, without needing a separate "seen" table.
DEDUPE_WINDOW_SECONDS = 20 * 60
VISITOR_COOKIE = "hf_vid"

_MOBILE_HINTS = ("iphone", "android", "mobile", "ipod")
_TABLET_HINTS = ("ipad", "tablet")


def _device_type(user_agent):
    ua = (user_agent or "").lower()
    if any(hint in ua for hint in _TABLET_HINTS):
        return "tablet"
    if any(hint in ua for hint in _MOBILE_HINTS):
        return "mobile"
    if ua:
        return "desktop"
    return "other"


def _referrer_host(referrer, this_host):
    if not referrer:
        return ""
    try:
        host = urlparse(referrer).netloc
    except ValueError:
        return ""
    if not host or host == this_host:
        return ""  # internal navigation is not an acquisition source
    return host[:255]


class VisitTrackingMiddleware:
    """Records a PageVisit for real, successful page views."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            self._maybe_record(request, response)
        except Exception:
            # Tracking must never be able to break a response that has
            # already been generated successfully.
            logger.warning("Visit tracking failed", exc_info=True)
        return response

    def _maybe_record(self, request, response):
        if request.method != "GET":
            return
        if not (200 <= response.status_code < 400):
            return
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return

        path = request.path
        if path.startswith(_SKIP_PREFIXES) or path.endswith(_SKIP_SUFFIXES):
            return
        agent = (request.META.get("HTTP_USER_AGENT") or "").lower()
        if any(hint in agent for hint in _BOT_HINTS):
            return

        # Staff browsing their own site are not customers.
        user = getattr(request, "user", None)
        if user is not None and user.is_staff:
            return
        # Only real pages: not redirects, files or JSON.
        if response.status_code != 200 or not response.get("Content-Type", "").startswith("text/html"):
            return

        # A random first-party cookie identifies the browser for a year, so
        # one person is one visitor across days and months. (The column keeps
        # its old name, session_key.)
        session_key = request.COOKIES.get(VISITOR_COOKIE, "")
        if not (len(session_key) == 32 and session_key.isalnum()):
            session_key = uuid.uuid4().hex
        response.set_cookie(
            VISITOR_COOKIE, session_key, max_age=60 * 60 * 24 * 400,
            httponly=True, samesite="Lax", secure=request.is_secure(),
        )

        if self._recently_seen(session_key, path):
            return

        PageVisit.objects.create(
            session_key=session_key,
            path=path[:255],
            referrer_host=_referrer_host(
                request.META.get("HTTP_REFERER", ""), request.get_host()
            ),
            device_type=_device_type(request.META.get("HTTP_USER_AGENT", "")),
            country=geo.get_country(request),
        )

    def _recently_seen(self, session_key, path):
        """True if this session already has a visit to this path within the
        de-dupe window. One extra indexed query, cheap compared to the
        alternative of a write on every single reload."""
        cutoff = timezone.now() - timezone.timedelta(seconds=DEDUPE_WINDOW_SECONDS)
        return PageVisit.objects.filter(
            session_key=session_key, path=path, created_at__gte=cutoff
        ).exists()
