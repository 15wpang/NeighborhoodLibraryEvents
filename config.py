
from pathlib import Path

# Main application directory
BASE_DIR = Path(__file__).resolve().parent

# Database settings
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "events.db"

# Event collection settings
COLLECTION_DAYS = 30

# Libraries included in the application
LIBRARIES = [
    "Deerfield Public Library",
    "Northbrook Public Library",
    "Vernon Area Public Library",
    "Highland Park Public Library",
    "Lake Forest Library",
]
