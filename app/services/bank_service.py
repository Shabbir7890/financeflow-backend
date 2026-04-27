import random
from datetime import datetime, timedelta

UK_MERCHANTS = {
    "HSBC": [
        {"merchant": "Tesco", "amount": 45.20}, {"merchant": "Sainsbury's", "amount": 32.50},
        {"merchant": "Costa Coffee", "amount": 4.50}, {"merchant": "TfL", "amount": 6.80},
        {"merchant": "Netflix", "amount": 12.99}, {"merchant": "Amazon", "amount": 29.99},
        {"merchant": "Deliveroo", "amount": 18.50}, {"merchant": "EDF Energy", "amount": 85.00},
        {"merchant": "Greggs", "amount": 5.60}, {"merchant": "Shell Fuel", "amount": 55.00},
    ],
    "Barclays": [
        {"merchant": "Asda", "amount": 52.30}, {"merchant": "Nandos", "amount": 22.00},
        {"merchant": "Uber", "amount": 12.50}, {"merchant": "Spotify", "amount": 9.99},
        {"merchant": "Primark", "amount": 35.00}, {"merchant": "National Rail", "amount": 28.40},
        {"merchant": "Pret A Manger", "amount": 7.80}, {"merchant": "British Gas", "amount": 72.00},
        {"merchant": "John Lewis", "amount": 89.99}, {"merchant": "Boots", "amount": 15.50},
    ],
    "Lloyds": [
        {"merchant": "Lidl", "amount": 38.90}, {"merchant": "Starbucks", "amount": 5.20},
        {"merchant": "Disney+", "amount": 7.99}, {"merchant": "Uber Eats", "amount": 24.50},
        {"merchant": "ASOS", "amount": 42.00}, {"merchant": "Vodafone", "amount": 35.00},
        {"merchant": "Morrisons", "amount": 48.60}, {"merchant": "BP Fuel", "amount": 62.00},
        {"merchant": "Argos", "amount": 34.99}, {"merchant": "Thames Water", "amount": 45.00},
    ],
}

# Default merchants for other banks
DEFAULT_MERCHANTS = [
    {"merchant": "Tesco", "amount": 42.00}, {"merchant": "Amazon", "amount": 25.99},
    {"merchant": "Costa Coffee", "amount": 4.80}, {"merchant": "TfL", "amount": 7.20},
    {"merchant": "Deliveroo", "amount": 16.50}, {"merchant": "Spotify", "amount": 9.99},
    {"merchant": "Aldi", "amount": 35.40}, {"merchant": "Shell Fuel", "amount": 58.00},
    {"merchant": "Netflix", "amount": 12.99}, {"merchant": "EE Mobile", "amount": 28.00},
]

def get_mock_transactions(bank_name: str) -> list:
    """Generate mock transactions for a bank."""
    merchants = UK_MERCHANTS.get(bank_name, DEFAULT_MERCHANTS)
    transactions = []
    today = datetime.now().date()
    
    for i in range(15):
        m = random.choice(merchants)
        variation = random.uniform(0.8, 1.3)
        tx_date = today - timedelta(days=random.randint(0, 60))
        transactions.append({
            "merchant": m["merchant"],
            "amount": round(m["amount"] * variation, 2),
            "date": str(tx_date),
            "description": f"Card payment to {m['merchant']}",
        })
    
    return transactions
