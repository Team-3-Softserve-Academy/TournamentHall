from flask import make_response, redirect
from flask_jwt_extended import create_access_token, set_access_cookies


def redirect_with_token(location, user_data):
    token = create_access_token(
        identity=str(user_data["user_id"]),
        additional_claims={
            "role": user_data["role"],
            "login": user_data["login"],
            "profile_id": user_data["profile_id"],
        },
    )
    response = make_response(redirect(location))
    set_access_cookies(response, token)
    return response