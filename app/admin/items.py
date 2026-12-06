from datetime import UTC, datetime

from flask import abort, flash, redirect, render_template, request, url_for
from ..extensions import db
from ..models import Item, Product, next_item_number
from ..services.inventory import ItemSearch, categories
from . import bp
from .forms import ItemForm


def get_item_or_404(item_id: int, in_trash: bool = False) -> Item:
    item = db.get_or_404(Item, item_id)
    if item.in_trash != in_trash:
        abort(404)
    return item


@bp.get("/items")
def item_list():
    search = ItemSearch.from_request(request)
    return render_template(
        "admin/items.html", items=search.run(), categories=categories(), search=search
    )


def identifier_is_free(item: Item, form: ItemForm) -> bool:
    """Whether no other copy of the chosen product is called the same (ignoring
    case). Trashed copies count too, so restoring one never causes a clash."""
    if form.identifier.data is None:
        return True  # the number is unique already
    others = db.session.execute(
        db.select(Item).where(Item.product_id == form.product_id.data, Item.id != item.id)
    ).scalars()
    for other in others:
        if other.shown_identifier.casefold() == form.identifier.data.casefold():
            form.identifier.errors.append(f"{other.display_name} is already called that.")
            return False
    return True


@bp.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
def item_edit(item_id: int):
    item = get_item_or_404(item_id)
    form = ItemForm(obj=item)
    form.product_id.choices = [
        (p.id, p.name)
        for p in db.session.execute(db.select(Product).order_by(Product.name)).scalars()
    ]
    if form.validate_on_submit() and identifier_is_free(item, form):
        item.identifier = form.identifier.data
        if form.product_id.data != item.product_id:
            # Moved to another product: take the next number there.
            item.number = next_item_number(db.session.connection(), form.product_id.data)
            item.product_id = form.product_id.data
        db.session.commit()
        db.session.refresh(item)  # load the new product for the message
        flash(f"Saved {item.display_name}.", "success")
        return redirect(url_for(".item_list"))
    return render_template("admin/item_form.html", form=form, item=item)


@bp.post("/items/<int:item_id>/trash")
def item_trash(item_id: int):
    item = get_item_or_404(item_id)
    if item.open_rental is not None:
        flash(f"{item.display_name} is rented out. It must be returned before it can "
              "be moved to the trash.", "error")
        return redirect(url_for(".item_edit", item_id=item.id))
    item.deleted_at = datetime.now(UTC)
    db.session.commit()
    flash(f"Moved {item.display_name} to the trash.", "success")
    return redirect(url_for(".item_list"))


@bp.get("/trash")
def trash():
    items = db.session.execute(
        db.select(Item).where(Item.deleted_at.is_not(None)).order_by(Item.deleted_at.desc())
    ).scalars().all()
    return render_template("admin/trash.html", items=items)


@bp.post("/trash/<int:item_id>/restore")
def item_restore(item_id: int):
    item = get_item_or_404(item_id, in_trash=True)
    item.deleted_at = None
    db.session.commit()
    flash(f"Restored {item.display_name}.", "success")
    return redirect(url_for(".trash"))


@bp.post("/trash/<int:item_id>/delete")
def item_delete(item_id: int):
    item = get_item_or_404(item_id, in_trash=True)
    name = item.display_name
    db.session.delete(item)
    db.session.commit()
    flash(f"Deleted {name} permanently, including its rental history and comments.",
          "success")
    return redirect(url_for(".trash"))
