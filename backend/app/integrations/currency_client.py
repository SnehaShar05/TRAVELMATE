import requests

CURRENCY_URL = "https://api.frankfurter.app/latest"
REQUEST_TIMEOUT = 15


def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    """Convert an amount between two ISO currency codes using Frankfurter."""
    if amount <= 0:
        raise ValueError("Amount must be positive")

    src = from_currency.strip().upper()
    dst = to_currency.strip().upper()

    if src == dst:
        return {
            "ok": True,
            "amount": amount,
            "from": src,
            "to": dst,
            "converted_amount": amount,
            "rate": 1.0,
        }

    resp = requests.get(
        CURRENCY_URL,
        params={"amount": amount, "from": src, "to": dst},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    rates = data.get("rates", {})

    if dst not in rates:
        return {"ok": False, "error": f"Unsupported target currency: {dst}"}

    converted = rates[dst]
    return {
        "ok": True,
        "amount": amount,
        "from": src,
        "to": dst,
        "converted_amount": converted,
        "rate": round(converted / amount, 6),
        "date": data.get("date"),
    }