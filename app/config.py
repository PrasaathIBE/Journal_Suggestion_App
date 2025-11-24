# app/config.py
import os
from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "journals")

# Optional: only for local dev; in production you’ll use DB instead
CSV_FALLBACK_PATH = os.getenv(
    "CSV_FALLBACK_PATH",
    "available-journal-master_export_13-Nov-2025.csv"
)

if not GOOGLE_API_KEY:
    raise ValueError("❌ GOOGLE_API_KEY not set in .env")

if not QDRANT_URL or not QDRANT_API_KEY:
    raise ValueError("❌ QDRANT_URL and QDRANT_API_KEY must be set in .env")