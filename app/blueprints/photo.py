from flask import Blueprint, Response, abort
from app.services.photo_service import get_photo
from flask_jwt_extended import jwt_required
import logging

photo_bp = Blueprint("photo", __name__)

@photo_bp.route("/photos/<path:key>", methods=["GET"])
def get_photo_by_key(key):

    photo_bytes, content_type = get_photo(key)
    logging.info(f"Requested key: {key}")

    if not photo_bytes:
        abort(404)

    return Response(
        photo_bytes,
        mimetype=content_type
    )
    