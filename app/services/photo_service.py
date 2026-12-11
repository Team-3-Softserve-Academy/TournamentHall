import logging
import os
import uuid
from database.repositories.image_repository import ImageRepository

logger = logging.getLogger(__name__)

MAX_PHOTO_BYTES = 2 * 1024 * 1024
CONTENT_TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}


def has_photo(file_storage):
    return bool(file_storage and file_storage.filename)


def save_photo(file_storage):
    extension = os.path.splitext(file_storage.filename)[1].lstrip(".").lower()
    if extension not in CONTENT_TYPES:
        return None, "Photo must be PNG, JPG or WEBP."
    data = file_storage.read()
    if not data:
        return None, "Photo file is empty."
    if len(data) > MAX_PHOTO_BYTES:
        return None, "Photo is too large (max 2 MB)."
    object_key = f"photos/{uuid.uuid4()}.{extension}"
    try:
        return ImageRepository().putImageByURL(data, CONTENT_TYPES[extension], object_key)
    except Exception:
        logger.exception("photo_service.save_photo failed")
        return None, "Photo upload failed. Try again later."

def get_photo(key):
    try:
        return ImageRepository().getImageByURL(key)
    except Exception:
        logger.exception("photo_service.get_photo failed")
        return None, None

       