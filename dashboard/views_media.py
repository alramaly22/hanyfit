"""Public delivery of uploaded pictures, and the dashboard upload endpoint."""

from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse, HttpResponseNotModified, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from store.dashboard import dashboard_required

from .media import store_upload
from .models import MediaAsset

ONE_YEAR = 60 * 60 * 24 * 365


@require_GET
def media_asset(request, pk, digest, ext):
    """Serve one stored picture.

    The URL contains the first 12 hex chars of the content hash, so it changes
    whenever the picture does; that is what makes it safe to tell browsers and
    the CDN to keep it for a year without ever revalidating.
    """
    asset = MediaAsset.objects.filter(pk=pk).only("sha256", "content_type", "data").first()
    if asset is None or asset.sha256[:12] != digest:
        raise Http404()

    etag = f'"{asset.sha256}"'
    if request.headers.get("If-None-Match") == etag:
        response = HttpResponseNotModified()
    else:
        response = HttpResponse(bytes(asset.data), content_type=asset.content_type)
    response["ETag"] = etag
    response["Cache-Control"] = f"public, max-age={ONE_YEAR}, s-maxage={ONE_YEAR}, immutable"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@dashboard_required
@require_POST
def media_upload(request):
    """AJAX upload used by the picture fields. Returns the public URL."""
    upload = request.FILES.get("file")
    if upload is None:
        return JsonResponse({"ok": False, "error": "No file received."}, status=400)
    try:
        asset = store_upload(upload, upload.name)
    except ValidationError as exc:
        return JsonResponse({"ok": False, "error": " ".join(exc.messages)}, status=400)
    return JsonResponse(
        {"ok": True, "url": asset.url, "width": asset.width, "height": asset.height, "size": asset.size}
    )
