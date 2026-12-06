from flask import Blueprint, render_template, redirect, url_for, flash
from flask_jwt_extended import jwt_required, get_jwt

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin", methods=["GET"])
@jwt_required()
def dashboard():
    if get_jwt().get("role") != "Admin":
        flash("Only admins can open this page.", "error")
        return redirect(url_for("index"))
    return render_template("admin.html")