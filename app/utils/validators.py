import hashlib
from werkzeug.security import generate_password_hash, check_password_hash

FORBIDDEN_CHARS = ";,'[].{}()<>\\|/&="

def hash_password(password):
    return generate_password_hash(password)

def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def hash_spy_key(key):
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def validate_password(password):
    if len(password) < 8 or not any(char.isdigit() for char in password):
        return "Password must be at least 8 characters long and contain a digit."
    return None

def has_forbidden_chars(text):
    if not text:
        return False

    return any(char in text for char in FORBIDDEN_CHARS)


def parse_knight_stats(strength_raw, dexterity_raw, protection_raw):
    try:
        strength = int(strength_raw)
        dexterity = int(dexterity_raw)
        protection = int(protection_raw)

        for value in (strength, dexterity, protection):
            if value < 1 or value > 20:
                return (None, "Stats must be between 1 and 20")

        return (strength, dexterity, protection), None
    except (ValueError, TypeError):
        return (None, "Stats must be integers between 1 and 20")