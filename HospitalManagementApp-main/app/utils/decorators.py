from functools import wraps
from flask import redirect, url_for, flash
from flask_login import current_user

def require_not_blacklisted(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if current_user.is_authenticated and current_user.blacklisted:
            flash("Your account is blacklisted. Contact admin.","danger")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrapper
