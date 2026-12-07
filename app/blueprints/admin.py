from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_jwt_extended import jwt_required, get_jwt
from app.services.house_service import get_admin_overview, admin_recognize_house

admin_bp = Blueprint("admin", __name__)


def _forbidden():
    flash("Only admins can open this page.", "error")
    return redirect(url_for("index"))


@admin_bp.route("/admin", methods=["GET"])
@jwt_required()
def dashboard():
    if get_jwt().get("role") != "Admin":
        return _forbidden()
    data, err = get_admin_overview()
    if err:
        abort(500)
    return render_template("admin.html", **data)


@admin_bp.route("/admin/houses/<int:house_id>/recognize", methods=["POST"])
@jwt_required()
def recognize_house(house_id):
    if get_jwt().get("role") != "Admin":
        return _forbidden()
    message, err = admin_recognize_house(house_id)
    flash(err or message, "error" if err else "success")
    return redirect(url_for("admin.dashboard"))