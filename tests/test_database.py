import pytest
from database.database import Database, DatabaseError


@pytest.fixture()
def db(tmp_path):
    return Database(tmp_path / "t.db")


def test_conversions_crud_and_filters(db):
    db.add_conversion("usd", "bdt", "100", "12000.00", "120")
    db.add_conversion("EUR", "BDT", "50", "6500.00", "130")
    rows, total = db.query_conversions(currency="USD")
    assert total == 1 and rows[0]["to_currency"] == "BDT"
    rows, _ = db.query_conversions(sort="amount", descending=False)
    assert [r["amount"] for r in rows] == ["50", "100"]
    assert db.delete_conversion([rows[0]["id"]]) == 1
    assert db.delete_all_conversions() == 1


def test_injection_is_inert(db):
    db.add_conversion("USD", "EUR", "1", "0.9", "0.9")
    rows, total = db.query_conversions(search="'; DROP TABLE conversions;--")
    assert total == 0
    assert db.query_conversions()[1] == 1


def test_validation(db):
    with pytest.raises(DatabaseError):
        db.add_conversion("US D", "EUR", "1", "1", "1")
    with pytest.raises(DatabaseError):
        db.add_favorite("USD", "USD")
    with pytest.raises(DatabaseError):
        db.add_alert("USD", "BDT", "-3", "above")


def test_favorites_settings_alerts_cache(db):
    assert db.add_favorite("usd", "bdt") and not db.add_favorite("USD", "BDT")
    assert len(db.favorites()) == 1
    db.remove_favorite("USD", "BDT")
    assert db.favorites() == []
    assert db.get_setting("decimals") == "2"
    db.set_setting("decimals", 4)
    assert db.get_setting("decimals") == "4"
    aid = db.add_alert("USD", "BDT", "125", "above")
    db.mark_alert(aid, True)
    assert db.alerts(only_enabled=True) == []
    db.cache_set("k", "{}")
    assert db.cache_info()["entries"] == 1
