# # app/qdrant_client.py
# from qdrant_client import QdrantClient
# from app.config import QDRANT_URL, QDRANT_API_KEY

# client = QdrantClient(
#     url=QDRANT_URL,
#     api_key=QDRANT_API_KEY,
#     prefer_grpc=False  # HTTP mode for Qdrant Cloud
# )

# app/qdrant_client.py
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

if not QDRANT_URL or not QDRANT_API_KEY:
    raise ValueError("❌ QDRANT_URL and QDRANT_API_KEY must be set in .env")

# This is the global client used everywhere
client = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY,
    prefer_grpc=False
)
