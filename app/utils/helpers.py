import uuid

def generate_uuid() -> str:
    return str(uuid.uuid4())

MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]

def get_month_name(month: int) -> str:
    if 1 <= month <= 12:
        return MONTH_NAMES[month]
    return ""

def format_currency(amount: float, currency: str = "GBP") -> str:
    symbols = {"GBP": "£", "USD": "$", "EUR": "€"}
    symbol = symbols.get(currency, "£")
    return f"{symbol}{amount:,.2f}"
