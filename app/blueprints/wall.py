from flask import Blueprint, render_template

wall_bp = Blueprint("wall", __name__)

@wall_bp.route("/the-wall")
def the_wall():
    return render_template("the_wall.html")