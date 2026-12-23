"""Turn an uploaded picture into a small, safe WebP and store it.

Security / robustness notes
---------------------------
* Only JPEG, PNG, WebP and GIF *photos* are accepted. SVG is refused on
  purpose: an uploaded SVG served from our own origin can carry script.
* The bytes are decoded and re-encoded with Pillow, so whatever the visitor
  uploaded (embedded payloads, EXIF location, polyglot files) is gone; only
  pixels survive.
* A pixel ceiling stops "decompression bomb" files from exhausting memory.
"""

import hashlib
import io

from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import MediaAsset

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 1600
WEBP_QUALITY = 82
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}

# Pillow's own guard raises past ~2x this value; we refuse earlier and cleanly.
Image.MAX_IMAGE_PIXELS = MAX_PIXELS * 2


def process_image(file_obj):
    """Return ``(webp_bytes, width, height)`` or raise ``ValidationError``."""
    raw = file_obj.read(MAX_UPLOAD_BYTES + 1)
    if not raw:
        raise ValidationError("That file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValidationError("That picture is too large (12 MB maximum).")

    try:
        image = Image.open(io.BytesIO(raw))
        fmt = image.format
        if fmt not in ALLOWED_FORMATS:
            raise ValidationError("Please upload a JPG, PNG, WebP or GIF picture.")
        if image.width * image.height > MAX_PIXELS:
            raise ValidationError("That picture has too many pixels. Please resize it first.")
        image = ImageOps.exif_transpose(image)
        image.load()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        raise ValidationError("We couldn't read that file as a picture.")

    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    image = image.convert("RGBA" if has_alpha else "RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)

    out = io.BytesIO()
    image.save(out, format="WEBP", quality=WEBP_QUALITY, method=4)
    return out.getvalue(), image.width, image.height


def store_upload(file_obj, original_name=""):
    """Process ``file_obj`` and return the (possibly pre-existing) MediaAsset."""
    data, width, height = process_image(file_obj)
    digest = hashlib.sha256(data).hexdigest()
    asset, _ = MediaAsset.objects.get_or_create(
        sha256=digest,
        defaults={
            "data": data,
            "content_type": "image/webp",
            "width": width,
            "height": height,
            "size": len(data),
            "original_name": (original_name or "")[:200],
        },
    )
    return asset
