from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_jwt_extended import jwt_required, get_jwt
from app.services.tournament_service import (
    get_all_tournaments, get_tournament, create_tournament, enroll, withdraw, today, hold_discipline,
)
from database.models import DISCIPLINES

tournaments_bp = Blueprint('tournaments', __name__)


def _render_list(form_data=None, error=None, status=200):
    tournaments, err = get_all_tournaments()
    if err is not None:
        abort(500)
    return render_template(
        "tournaments.html",
        tournaments=tournaments,
        disciplines=DISCIPLINES,
        form_data=form_data or {},
        error_banner=error,
        today=today().isoformat(),
    ), status


@tournaments_bp.route('/tournaments', methods=['GET'])
@jwt_required()
def tournaments():
    return _render_list()


@tournaments_bp.route('/tournaments', methods=['POST'])
@jwt_required()
def create():
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only lords can proclaim tournaments.", "error")
        return redirect(url_for('tournaments.tournaments'))

    data = request.form.to_dict()
    data["disciplines"] = request.form.getlist("disciplines")
    result, err = create_tournament(claims.get("profile_id"), data)
    if err:
        return _render_list(form_data=data, error=err, status=400)

    flash(result["message"], "success")
    return redirect(url_for('tournaments.tournament', tournament_id=result["id"]))


@tournaments_bp.route('/tournaments/<int:tournament_id>', methods=['GET'])
@jwt_required()
def tournament(tournament_id):
    claims = get_jwt()
    profile_id = claims.get("profile_id")
    knight_id = int(profile_id) if claims.get("role") == "Knight" else None
    lord_id = int(profile_id) if claims.get("role") == "Lord" else None
    data, err = get_tournament(tournament_id, knight_id, lord_id)
    if err is not None:
        abort(500)
    if data is None:
        abort(404)
    return render_template("tournament.html", t=data)


def _knight_action(tournament_id, action):
    claims = get_jwt()
    if claims.get("role") != "Knight":
        flash("Only knights can enroll in tournaments.", "error")
    else:
        message, err = action(claims.get("profile_id"), tournament_id, request.form.get("discipline"))
        flash(err or message, "error" if err else "success")
    return redirect(url_for('tournaments.tournament', tournament_id=tournament_id))


@tournaments_bp.route('/tournaments/<int:tournament_id>/enroll', methods=['POST'])
@jwt_required()
def enroll_knight(tournament_id):
    return _knight_action(tournament_id, enroll)


@tournaments_bp.route('/tournaments/<int:tournament_id>/withdraw', methods=['POST'])
@jwt_required()
def withdraw_knight(tournament_id):
    return _knight_action(tournament_id, withdraw)

@tournaments_bp.route('/tournaments/<int:tournament_id>/hold', methods=['POST'])
@jwt_required()
def hold(tournament_id):
    claims = get_jwt()
    if claims.get("role") != "Lord":
        flash("Only the lord who proclaimed the tournament can hold it.", "error")
    else:
        message, err = hold_discipline(claims.get("profile_id"), tournament_id, request.form.get("discipline"))
        flash(err or message, "error" if err else "success")
    return redirect(url_for('tournaments.tournament', tournament_id=tournament_id))