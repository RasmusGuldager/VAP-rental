from datetime import UTC, datetime

from app.models import Item, Product
from app.services.labels import label_text, qr_svg


def test_label_text_has_prefix():
    assert label_text(Item(code="K7F2Q8")) == "VAP-K7F2Q8"


def test_qr_is_regular_version_1():
    svg = qr_svg("VAP-K7F2Q8")
    # Version 1 is 21 modules, plus a 2-module border on each side.
    assert 'viewBox="0 0 25 25"' in svg


def test_label_sheet(client, db, make_user, login):
    login(make_user(is_admin=True))
    item = Item(code="K7F2Q8", product=Product(name="Basler ace"), number=5,
                identifier="Lab B")
    trashed = Item(code="TRASH1", product=Product(name="Old"), deleted_at=datetime.now(UTC))
    db.session.add_all([item, trashed])
    db.session.commit()

    assert client.get("/admin/labels").status_code == 200
    page = client.get(
        f"/admin/labels/print?item={item.id}&item={trashed.id}"
    ).get_data(as_text=True)
    # Two labels for the item: one with the QR code, one without for its spot.
    assert page.count("VAP-K7F2Q8") == 2
    # The product name, without the identifier.
    assert page.count("Basler ace") == 2
    assert "Lab B" not in page and "#5" not in page
    assert page.count("<svg") == 1
    assert "VAP-TRASH1" not in page
