"""Explicit database seed script.

Populates a realistic menu (13 items across 4 categories).
Never runs automatically on import; execute directly or call seed_database().
"""

import sys
from pathlib import Path

# Add project root to sys.path if running as script
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.connection import get_db_connection
from database.schema import init_db
from database.repository import normalize_name

SEED_MENU_ITEMS = [
    # Biryani & Rice
    {
        "name": "Chicken Biryani",
        "category": "Biryani & Rice",
        "description": "Aromatic basmati rice cooked with spiced tender chicken and herbs.",
        "price": 250.00,
        "stock": 25,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Mutton Biryani",
        "category": "Biryani & Rice",
        "description": "Rich and flavorful layered mutton and saffron basmati rice.",
        "price": 350.00,
        "stock": 15,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Veg Dum Biryani",
        "category": "Biryani & Rice",
        "description": "Fragrant basmati rice layered with garden fresh seasoned vegetables.",
        "price": 180.00,
        "stock": 20,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Jeera Rice",
        "category": "Biryani & Rice",
        "description": "Basmati rice tempered with roasted cumin seeds and ghee.",
        "price": 120.00,
        "stock": 30,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    # Burgers & Sandwiches
    {
        "name": "Chicken Burger",
        "category": "Burgers & Sandwiches",
        "description": "Juicy grilled chicken patty with lettuce, tomatoes, and creamy mayo.",
        "price": 150.00,
        "stock": 30,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Veggie Delight Burger",
        "category": "Burgers & Sandwiches",
        "description": "Crispy mixed vegetable patty with fresh veggies and tangy herb sauce.",
        "price": 110.00,
        "stock": 25,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Paneer Tikka Sandwich",
        "category": "Burgers & Sandwiches",
        "description": "Spiced paneer cubes grilled between buttered golden bread slices.",
        "price": 130.00,
        "stock": 20,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    # Beverages
    {
        "name": "Coke",
        "category": "Beverages",
        "description": "Chilled classic Coca-Cola can (330ml).",
        "price": 50.00,
        "stock": 50,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Masala Chai",
        "category": "Beverages",
        "description": "Freshly brewed hot Indian tea with crushed ginger and aromatic cardamom.",
        "price": 30.00,
        "stock": 40,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Fresh Lime Soda",
        "category": "Beverages",
        "description": "Refreshing bubbly lime soda with fresh mint and black salt.",
        "price": 60.00,
        "stock": 35,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "Mango Lassi",
        "category": "Beverages",
        "description": "Thick sweet yogurt drink blended with ripe Alphonso mango pulp.",
        "price": 80.00,
        "stock": 25,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    # Desserts & Sides
    {
        "name": "Gulab Jamun",
        "category": "Desserts & Sides",
        "description": "Soft warm milk dumplings soaked in cardamom sugar syrup (2 pcs).",
        "price": 70.00,
        "stock": 30,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
    {
        "name": "French Fries",
        "category": "Desserts & Sides",
        "description": "Crispy golden salted potato fries served with dip.",
        "price": 90.00,
        "stock": 40,
        "available": 1,
        "pending_review": 0,
        "created_by": "system",
    },
]


def seed_database(db_path: str | None = None) -> None:
    """Initializes schema and seeds menu items."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    for item in SEED_MENU_ITEMS:
        norm_name = normalize_name(item["name"])
        cursor.execute(
            """
            INSERT INTO menu (name, normalized_name, category, description, price, stock, available, pending_review, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                normalized_name = excluded.normalized_name,
                category = excluded.category,
                description = excluded.description,
                price = excluded.price,
                stock = excluded.stock,
                available = excluded.available,
                pending_review = excluded.pending_review,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (
                item["name"],
                norm_name,
                item["category"],
                item["description"],
                item["price"],
                item["stock"],
                item["available"],
                item["pending_review"],
                item["created_by"],
            ),
        )

    cursor.close()
    conn.close()


if __name__ == "__main__":
    seed_database()
    print("Database seeded successfully with initial menu items.")
