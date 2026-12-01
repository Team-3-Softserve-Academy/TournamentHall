
from database.repositories.image_repository import ImageRepository
import uuid


def save_photo(file_storage):
    if not "." in file_storage.filename:
        return None, "File without extension"
    extension = file_storage.filename.rsplit(".", 1)[1].lower()
    allowed_extensions = ["png", "jpg", "jpeg", "webp"]
    if extension not in allowed_extensions:
        return None, "Unsupported image format"
    object_key = f"tournaments/{uuid.uuid4()}.{extension}"
    image_bytes = file_storage.read()

    image_repo = ImageRepository()
    key, err = image_repo.putImageByURL(image_bytes, extension, object_key)
    return key, err

def get_photo(key):
    image_repo = ImageRepository()
    byte_image, image_type = image_repo.getImageByURL(key)
    return byte_image, image_type

       