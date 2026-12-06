from flask import Blueprint, render_template, abort, request, flash, redirect, url_for
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.services.cabinet_service import get_cabinet
from app.services.house_service import get_all_houses, approve_house
from app.services.knight_membership_verification_service import decide_join_request
from app.services.lord_membership_service import decide_lord_request
from app.services.profile_service import change_login, change_password, update_profile, change_house, change_photo
from app.services.wall_service import return_from_wall
from app.utils.tokens import redirect_with_token

cabinet_bp = Blueprint('cabinet', __name__)

@cabinet_bp.route('/cabinet', methods=['GET'])
@jwt_required()
def cabinet():
    if get_jwt().get("role") == "Admin":
        return redirect(url_for('admin.dashboard'))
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

@cabinet_bp.route('/cabinet/edit', methods=['GET'])
@jwt_required()
def edit():
    data, err = get_cabinet(get_jwt_identity())
    if err is not None:
        abort(500)
    houses, _ = get_all_houses()
    return render_template("edit_profile.html", profile=data, houses=houses or [])


def _back_to_edit(message, err):
    flash(err or message, "error" if err else "success")
    return redirect(url_for('cabinet.edit'))


@cabinet_bp.route('/cabinet/edit/login', methods=['POST'])
@jwt_required()
def edit_login():
    user_data, err = change_login(get_jwt_identity(), request.form.get("login"), request.form.get("current_password"))
    if err:
        return _back_to_edit(None, err)
    flash("Login changed.", "success")
    return redirect_with_token(url_for('cabinet.edit'), user_data)


@cabinet_bp.route('/cabinet/edit/password', methods=['POST'])
@jwt_required()
def edit_password():
    message, err = change_password(
        get_jwt_identity(),
        request.form.get("current_password"),
        request.form.get("new_password"),
        request.form.get("confirm_password"),
    )
    return _back_to_edit(message, err)


@cabinet_bp.route('/cabinet/edit/profile', methods=['POST'])
@jwt_required()
def edit_profile():
    message, err = update_profile(get_jwt_identity(), request.form.to_dict())
    return _back_to_edit(message, err)


@cabinet_bp.route('/cabinet/edit/house', methods=['POST'])
@jwt_required()
def edit_house():
    message, err = change_house(get_jwt_identity(), request.form.to_dict())
    return _back_to_edit(message, err)

@cabinet_bp.route('/cabinet/edit/photo', methods=['POST'])
@jwt_required()
def edit_photo():
    message, err = change_photo(get_jwt_identity(), request.files.get("photo"))
    return _back_to_edit(message, err)

@cabinet_bp.route('/cabinet/houses/<int:house_id>/approve', methods=['POST'])
@jwt_required()
def recognize_house(house_id):
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only heads of houses can approve new houses.", "error")
        return redirect(url_for('cabinet.cabinet'))
    message, err = approve_house(claims.get("profile_id"), house_id)
    flash(err or message, "error" if err else "success")
    return redirect(url_for('cabinet.cabinet'))

@cabinet_bp.route('/cabinet/lord-requests/<int:lord_id>', methods=['POST'])
@jwt_required()
def lord_request(lord_id):
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only the head of the house can decide lord requests.", "error")
        return redirect(url_for('cabinet.cabinet'))
    message, err = decide_lord_request(claims.get("profile_id"), lord_id, request.form.get("decision"))
    flash(err or message, "error" if err else "success")
    return redirect(url_for('cabinet.cabinet'))