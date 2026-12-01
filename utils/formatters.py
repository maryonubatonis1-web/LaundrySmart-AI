from datetime import datetime


def format_rupiah(value: float | int) -> str:
    return f"Rp{float(value):,.0f}".replace(",", ".")


def format_date(value: str | datetime) -> str:
    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y")
    try:
        return datetime.fromisoformat(str(value)[:19]).strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return str(value)


def format_weight(value: float | int) -> str:
    weight = float(value)
    formatted = f"{weight:.1f}".rstrip("0").rstrip(".")
    return f"{formatted.replace('.', ',')} kg"
