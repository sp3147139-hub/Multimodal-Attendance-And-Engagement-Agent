import re

def validate_email(email):
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email))

def validate_password_strength(password):
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    return True, ""
