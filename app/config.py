import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_COOKIE_SECURE = False
    JWT_COOKIE_CSRF_PROTECT = False
    JWT_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SAMESITE = "Lax"

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    WALL_EXEMPT_IPS = {
        ip.strip() for ip in os.getenv("WALL_EXEMPT_IPS", "127.0.0.1").split(",") if ip.strip()
    }

    WALL_EXEMPT_IPS = {
        ip.strip() for ip in os.getenv("WALL_EXEMPT_IPS", "127.0.0.1").split(",") if ip.strip()
    }
