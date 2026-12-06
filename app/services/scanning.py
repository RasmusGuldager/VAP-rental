"""Turn scanned or typed text into an item or a card number."""

import re

from ..extensions import db
from ..models import Item
from .codes import ALPHABET, ITEM_PREFIX, LENGTH

CARD_NUMBER = re.compile(r"\d{6}")
_CODE = re.compile(f"[{ALPHABET}]{{{LENGTH}}}")


class ScanError(Exception):
    """A scan that can't be used. The message is shown to the user."""


def normalize_card_number(text: str) -> str:
    card = text.strip()
    if not CARD_NUMBER.fullmatch(card):
        raise ScanError("That is not an AAU card number. It should be 6 digits.")
    return card


def find_item(text: str) -> Item:
    """Look up the item a label (or a typed code) refers to.

    Scanned labels have a prefix (``VAP-K7F2Q8``); a code typed by hand may leave it out.
    """
    code = text.strip().upper().replace(" ", "").removeprefix(ITEM_PREFIX)
    if not _CODE.fullmatch(code):
        raise ScanError("This code is not part of the VAP-LAB rental system.")
    item = db.session.execute(db.select(Item).filter_by(code=code)).scalar_one_or_none()
    if item is None or item.in_trash:
        raise ScanError(f"No item has the code {code}.")
    return item
