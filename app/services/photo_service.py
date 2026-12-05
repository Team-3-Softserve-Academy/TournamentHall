import logging
import os
import uuid
from database.repositories.image_repository import ImageRepository

logger = logging.getLogger(__name__)

CONTENT_TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}


def has_photo(file_storage):
    return bool(file_storage and file_storage.filename)


def save_photo(file_storage):
    extension = os.path.splitext(file_storage.filename)[1].lstrip(".").lower()
    if extension not in CONTENT_TYPES:
        return None, "Photo must be PNG, JPG or WEBP."
    object_key = f"photos/{uuid.uuid4()}.{extension}"
    try:
        return ImageRepository().putImageByURL(file_storage.read(), CONTENT_TYPES[extension], object_key)
    except Exception:
        logger.exception("photo_service.save_photo failed")
        return None, "Photo upload failed. Try again later."

def get_photo(key):
    try:
        return ImageRepository().getImageByURL(key)
    except Exception:
        logger.exception("photo_service.get_photo failed")
        return None, None

       