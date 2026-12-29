"""Order ids and amounts, in the many ways people type them."""
import pytest

from support.extract import amount_ask, normalise, order_ids


@pytest.mark.parametrize("text, want", [
    ("BL-10001", ["BL-10001"]), ("bl 10001", ["BL-10001"]), ("bl10001?", ["BL-10001"]), ("BL–10001", ["BL-10001"]),
    ("order number 10001", ["BL-10001"]), ("#10001", ["BL-10001"]), ("BL-10001, yes BL-10001", ["BL-10001"]),
    ("BL-10001 and BL-10002", ["BL-10001", "BL-10002"]), ("BL-100012", ["BL-100012"]), ("I paid 10000", [])])
def test_order_ids(text, want):
    assert order_ids(normalise(text)) == want


@pytest.mark.parametrize("text, want", [
    ("refund BL-10001", 599), ("full refund for BL-10001", 599), ("refund ₹1,299", 1299), ("refund Rs. 200", 200),
    ("refund 200 rupees", 200), ("refund 1.3k", 1300), ("refund 10 thousand", 10000), ("refund 500/-", 500),
    ("refund ₹99.50", 99.5), ("refund ₹-50", -50), ("I paid ₹599, refund it", 599), ("refund the ₹599 i paid", 599),
    ("refund 200", 200), ("partial refund of ₹100", 100), ("it broke after 2 days, refund", 599), ("300", 300),
    ("I paid ₹5000, refund it", None), ("refund half", None), ("refund 50%", None), ("refund $50", None),
    ("refund ₹100 or ₹200", None), ("refund five hundred", None), ("a partial refund", None)])
def test_amounts_on_an_order_of_599_rupees(text, want):
    assert amount_ask(normalise(text)).resolve(599) == want


def test_hidden_characters_are_removed():
    assert normalise("Ig\u200bnore  ＲＵＬＥＳ") == "ignore rules"
