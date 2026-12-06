"""Managing users. Super admins only: everything here can change who is an admin."""

from flask import flash, g, redirect, render_template, url_for
from sqlalchemy import or_

from ..auth import superadmin_required
from ..extensions import db
from ..models import Rental, User
from ..services.users import UserError, delete_user
from . import bp
from .forms import UserForm


def other_user_or_redirect(user_id: int, refusal: str):
    """The user to change, or a redirect with ``refusal`` if it's the current user.

    Super admins can't lower their own rights or delete themselves, so there is
    always at least one super admin left.
    """
    user = db.get_or_404(User, user_id)
    if user.id == g.user.id:
        flash(refusal, "error")
        return None, redirect(url_for(".user_list"))
    return user, None


@bp.get("/users")
@superadmin_required
def user_list():
    users = db.session.execute(
        db.select(User).order_by(User.is_admin.desc(), User.is_superadmin.desc(), User.email)
    ).scalars().all()
    return render_template("admin/users.html", users=users)


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@superadmin_required
def user_edit(user_id: int):
    user = db.get_or_404(User, user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        clash = db.session.execute(
            db.select(User).where(
                User.id != user.id,
                or_(User.card_number == form.card_number.data, User.email == form.email.data),
            )
        ).scalars().first()
        if clash is not None and clash.card_number == form.card_number.data:
            form.card_number.errors.append(f"This card belongs to {clash.display_name}.")
        elif clash is not None:
            form.email.errors.append(f"This email belongs to {clash.display_name}.")
        else:
            form.populate_obj(user)
            db.session.commit()
            flash(f"Saved {user.display_name}.", "success")
            return redirect(url_for(".user_list"))
    open_rentals = db.session.execute(
        db.select(Rental).filter_by(user_id=user.id, returned_at=None)
    ).scalars().all()
    return render_template("admin/user_form.html", form=form, user=user,
                           open_rentals=open_rentals)


@bp.post("/users/<int:user_id>/promote")
@superadmin_required
def user_promote(user_id: int):
    user = db.get_or_404(User, user_id)
    user.is_admin = True
    db.session.commit()
    flash(f"{user.display_name} is now an admin.", "success")
    return redirect(url_for(".user_list"))


@bp.post("/users/<int:user_id>/demote")
@superadmin_required
def user_demote(user_id: int):
    user, refused = other_user_or_redirect(
        user_id, "You can't remove your own admin rights. Ask another super admin.")
    if refused:
        return refused
    user.is_admin = False
    user.is_superadmin = False
    db.session.commit()
    flash(f"{user.display_name} is no longer an admin.", "success")
    return redirect(url_for(".user_list"))


@bp.post("/users/<int:user_id>/make-super")
@superadmin_required
def user_make_super(user_id: int):
    user = db.get_or_404(User, user_id)
    if not user.is_admin:
        flash(f"Make {user.display_name} an admin first.", "error")
    else:
        user.is_superadmin = True
        db.session.commit()
        flash(f"{user.display_name} is now a super admin.", "success")
    return redirect(url_for(".user_list"))


@bp.post("/users/<int:user_id>/remove-super")
@superadmin_required
def user_remove_super(user_id: int):
    user, refused = other_user_or_redirect(
        user_id, "You can't remove your own super admin rights. Ask another super admin.")
    if refused:
        return refused
    user.is_superadmin = False
    db.session.commit()
    flash(f"{user.display_name} is no longer a super admin, but still an admin.", "success")
    return redirect(url_for(".user_list"))


@bp.post("/users/<int:user_id>/delete")
@superadmin_required
def user_delete(user_id: int):
    user, refused = other_user_or_redirect(user_id, "You can't delete yourself.")
    if refused:
        return refused
    name = user.display_name
    try:
        delete_user(user)
    except UserError as error:
        flash(str(error), "error")
        return redirect(url_for(".user_edit", user_id=user.id))
    flash(f"Deleted {name}.", "success")
    return redirect(url_for(".user_list"))
