"""Rules for deleting users, shared by the admin pages and the CLI."""

from ..extensions import db
from ..models import Comment, Rental, User


class UserError(Exception):
    """A user change that isn't allowed. The message is shown to the admin."""


def other_superadmins(user: User) -> bool:
    return db.session.execute(
        db.select(User.id).where(User.is_admin, User.is_superadmin, User.id != user.id)
    ).first() is not None


def delete_user(user: User) -> None:
    """Delete ``user``. Only users without history can be deleted, so rentals and
    notes always keep their author."""
    has_history = db.session.execute(
        db.select(Rental.id).where(
            (Rental.user_id == user.id) | (Rental.returned_by_id == user.id)
        )
    ).first() or db.session.execute(
        db.select(Comment.id).filter_by(user_id=user.id)
    ).first()
    if has_history:
        raise UserError(f"{user.email} has rentals or notes, so they can't be deleted.")
    if user.is_superadmin and not other_superadmins(user):
        raise UserError(f"{user.email} is the only super admin.")
    db.session.delete(user)
    db.session.commit()
