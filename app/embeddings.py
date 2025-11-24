# app/embeddings.py
import os
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import GOOGLE_API_KEY

# Set env var for Google client
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

# Global embedding model (reused everywhere)
embedding_model = GoogleGenerativeAIEmbeddings(
    model="models/text-embedding-004"
)