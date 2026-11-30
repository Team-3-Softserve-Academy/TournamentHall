from flask import Blueprint, render_template, abort, request, flash, redirect, url_for
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.services.cabinet_service import get_cabinet
from app.services.knight_membership_verification_service import decide_join_request
from app.services.wall_service import return_from_wall

cabinet_bp = Blueprint('cabinet', __name__)

@cabinet_bp.route('/cabinet', methods=['GET'])
@jwt_required()
def cabinet():
    data, err = get_cabinet(get_jwt_identity())
    if err is not None:
        abort(500)
    return render_template("cabinet.html", profile=data)

@cabinet_bp.route('/cabinet/requests/<int:knight_id>', methods=['POST'])
@jwt_required()
def join_request(knight_id):
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only lords can manage join requests.", "error")
        return redirect(url_for('cabinet.cabinet'))

    message, err = decide_join_request(claims.get("profile_id"), knight_id, request.form.get("decision"))
    flash(err or message, "error" if err else "success")
    return redirect(url_for('cabinet.cabinet'))

@cabinet_bp.route('/cabinet/wall/<int:knight_id>/return', methods=['POST'])
@jwt_required()
def return_knight(knight_id):
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only lords can return knights from the Wall.", "error")
        return redirect(url_for('cabinet.cabinet'))

    message, err = return_from_wall(claims.get("profile_id"), knight_id)
    flash(err or message, "error" if err else "success")
    return redirect(url_for('cabinet.cabinet'))