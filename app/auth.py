"""Who is using the app right now.

Everyone, admins included, is identified by scanning their card. The user id is
kept in the session cookie, and loaded into ``g.user`` on every request.
"""

from functools import wraps
from urllib.parse import urlsplit

from flask import abort, g, make_response, redirect, request, session, url_for

from .extensions import db
from .models import User


def load_current_user() -> None:
    user_id = session.get("user_id")
    g.user = db.session.get(User, user_id) if user_id is not None else None


def log_in(user: User) -> None:
    session.clear()
    session.permanent = True
    session["user_id"] = user.id


def log_out() -> None:
    session.clear()


def to_sign_in():
    """Send someone who isn't signed in to the start page, and back here afterwards."""
    if request.headers.get("HX-Request"):
        # A plain redirect would make htmx swap the whole start page into the part
        # of the page it updates. Load the full page instead, and come back to the
        # page the user was on (not the htmx endpoint, which only takes POSTs).
        page = urlsplit(request.headers.get("HX-Current-URL", "")).path or None
        response = make_response("", 204)
        response.headers["HX-Redirect"] = url_for("rental.index", next=page)
        return response
    return redirect(url_for("rental.index", next=request.path))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return to_sign_in()
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return to_sign_in()
        if not g.user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def superadmin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return to_sign_in()
        if not (g.user.is_admin and g.user.is_superadmin):
            abort(403)
        return view(*args, **kwargs)

    return wrapped
