"""Main application entrypoint."""

import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.seed import seed_database
from app import app

if __name__ == "__main__":
    print("🌱 Initializing and seeding database...")
    seed_database()
    print("🚀 Starting Food Ordering AI Agent server on http://127.0.0.1:5000 ...")
    app.run(host="0.0.0.0", port=5000, debug=True)
