import io
from types import SimpleNamespace

from werkzeug.datastructures import FileStorage

MB = 1024 * 1024


def knight(strength=5, dexterity=5, protection=5, weapon=None, armor=None, gold=50):
    return SimpleNamespace(strength=strength, dexterity=dexterity, protection=protection,
                           weapon=weapon, armor=armor, gold=gold)


def item(stat, bonus, item_id=1, name="Longsword", slot="weapon", price=40):
    return SimpleNamespace(id=item_id, name=name, slot=slot, stat=stat, bonus=bonus, price=price)


def entry(entry_id, of_knight):
    return SimpleNamespace(id=entry_id, knight=of_knight, roll=None, score=None, is_winner=None)


def discipline(name, entries):
    return SimpleNamespace(discipline=name, entries=entries, held_at=None)


def photo(size, filename="me.png"):
    return FileStorage(stream=io.BytesIO(b"x" * size), filename=filename)