from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_jwt_extended import jwt_required, get_jwt
from app.services.shop_service import get_shop, buy_item

shop_bp = Blueprint("shop", __name__)


def _knight_id():
    claims = get_jwt()
    return int(claims["profile_id"]) if claims.get("role") == "Knight" else None


@shop_bp.route("/shop", methods=["GET"])
@jwt_required()
def shop():
    knight_id = _knight_id()
    if knight_id is None:
        flash("Only knights can use the shop.", "error")
        return redirect(url_for("index"))
    data, err = get_shop(knight_id)
    if err:
        abort(500)
    return render_template("shop.html", shop=data)


@shop_bp.route("/shop/<int:item_id>/buy", methods=["POST"])
@jwt_required()
def buy(item_id):
    knight_id = _knight_id()
    if knight_id is None:
        flash("Only knights can use the shop.", "error")
        return redirect(url_for("index"))
    message, err = buy_item(knight_id, item_id)
    flash(err or message, "error" if err else "success")
    return redirect(url_for("shop.shop"))