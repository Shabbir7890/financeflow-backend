import csv
import io
from typing import List, Tuple

CATEGORY_KEYWORDS = {
    "Food & Dining": ["restaurant", "cafe", "coffee", "mcdonald", "burger", "pizza", "sushi", 
                       "deliveroo", "uber eats", "just eat", "greggs", "nandos", "pret", 
                       "starbucks", "costa", "subway", "kfc", "dominos", "tesco", "sainsbury",
                       "aldi", "lidl", "asda", "morrisons", "waitrose", "co-op", "grocery",
                       "food", "dining", "eat", "meal"],
    "Shopping": ["amazon", "ebay", "asos", "zara", "h&m", "primark", "next", "john lewis",
                 "argos", "currys", "ikea", "boots", "superdrug", "shop", "store", "retail",
                 "clothing", "fashion", "purchase"],
    "Transportation": ["uber", "taxi", "bus", "train", "tube", "metro", "tfl", "fuel", 
                       "petrol", "shell", "bp", "esso", "parking", "car", "transport",
                       "national rail", "oyster", "railcard"],
    "Entertainment": ["netflix", "spotify", "disney", "cinema", "theatre", "concert", 
                      "gaming", "steam", "playstation", "xbox", "apple music", "youtube",
                      "sky", "now tv", "prime video", "audible"],
    "Bills & Utilities": ["electric", "gas", "water", "internet", "broadband", "phone", 
                          "mobile", "ee", "vodafone", "three", "o2", "bt", "virgin",
                          "council tax", "rent", "mortgage", "insurance", "edf", "british gas",
                          "thames water", "sky", "utility"],
    "Healthcare": ["pharmacy", "doctor", "dentist", "hospital", "nhs", "health", "medical",
                   "prescription", "optician", "specsavers"],
    "Travel": ["hotel", "airbnb", "booking.com", "flight", "ryanair", "easyjet", "british airways",
               "travel", "holiday", "vacation"],
    "Education": ["university", "school", "course", "udemy", "coursera", "book", "tuition"],
    "Income": ["salary", "wage", "payment received", "refund", "cashback", "interest", "dividend"],
}

def parse_csv(text: str) -> dict:
    """Parse CSV text and return columns and rows."""
    reader = csv.DictReader(io.StringIO(text))
    columns = reader.fieldnames or []
    rows = []
    for row in reader:
        rows.append(dict(row))
    return {"columns": columns, "rows": rows}

def categorize_transaction(merchant: str, categories: List[Tuple[str, str]]) -> Tuple[str, str]:
    """Auto-categorize a transaction based on merchant name."""
    merchant_lower = merchant.lower() if merchant else ""
    
    cat_name_to_id = {}
    for cat_id, cat_name in categories:
        cat_name_to_id[cat_name] = cat_id
    
    for category_name, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in merchant_lower:
                cat_id = cat_name_to_id.get(category_name)
                if cat_id:
                    return cat_id, category_name
    
    other_id = cat_name_to_id.get("Other")
    return other_id, "Other"
