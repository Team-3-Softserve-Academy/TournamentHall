
from database.repositories.image_repository import ImageRepository
import uuid


def save_photo(file_storage):
    extension = file_storage.filename.rsplit(".", 1)[1].lower()
    object_key = f"tournaments/{uuid.uuid4()}.{extension}"
    image_bytes = file_storage.read()

    image_repo = ImageRepository()
    key, err = image_repo.putImageByURL(image_bytes, extension, object_key)
    return key, err

def get_photo(key):
    image_repo = ImageRepository()
    byte_image, image_type = image_repo.getImageByURL(key)
    return byte_image, image_type

       