from flask import Blueprint, render_template, abort
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.cabinet_service import get_cabinet

cabinet_bp = Blueprint('cabinet', __name__)

@cabinet_bp.route('/cabinet', methods=['GET'])
@jwt_required()
def cabinet():
    data, err = get_cabinet(get_jwt_identity())
    if err is not None:
        abort(500)
    return render_template("cabinet.html", profile=data)