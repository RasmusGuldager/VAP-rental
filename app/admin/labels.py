from flask import render_template, request

from ..extensions import db
from ..models import Item, Product
from ..services.labels import label_text, qr_svg
from . import bp


@bp.get("/labels")
def labels():
    """Choose which labels to print."""
    items = db.session.execute(
        db.select(Item).join(Item.product).where(Item.deleted_at.is_(None))
        .order_by(Product.name, Item.number)
    ).scalars().all()
    return render_template("admin/labels.html", items=items)


@bp.get("/labels/print")
def labels_print():
    """A sheet of stickers for the items chosen on /labels.

    Each item gets two: one with the QR code, for the item itself, and one without,
    for the spot where the item is kept, so it can be found again when returning it.
    """
    item_ids = request.args.getlist("item", type=int)
    items = db.session.execute(
        db.select(Item)
        .join(Item.product)
        .where(Item.id.in_(item_ids), Item.deleted_at.is_(None))
        .order_by(Product.name, Item.number)
    ).scalars().all()
    stickers = []
    for item in items:
        text = label_text(item)
        # The product name only: the identifier is not printed.
        stickers.append({"qr": qr_svg(text), "code": text, "name": item.product.name})
        stickers.append({"qr": None, "code": text, "name": item.product.name})
    return render_template("admin/labels_print.html", stickers=stickers)
