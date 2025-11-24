# # app/ingestion.py
# import time
# import hashlib
# from typing import List, Dict

# import pandas as pd
# from qdrant_client.http import models as rest_models

# from app.config import QDRANT_COLLECTION, CSV_FALLBACK_PATH
# from app.embeddings import embedding_model
# from app.qdrant_client import client as qdrant_client


# REQUIRED_COLS = ["_id", "Journal_Name", "Special_Issue_Name", "Special_Issue_keywords"]


# def fetch_journal_data() -> pd.DataFrame:
#     """
#     ⚠️ PRODUCTION NOTE:
#     Replace this with your PostgreSQL function, e.g.:

#         from your_db_layer import get_journal_df
#         df = get_journal_df()
#         return df[REQUIRED_COLS].copy()

#     For now, we read from CSV for development/testing.
#     """
#     df = pd.read_csv(CSV_FALLBACK_PATH, dtype=str).fillna("")
#     missing = [c for c in REQUIRED_COLS if c not in df.columns]
#     if missing:
#         raise ValueError(f"Missing required columns in data: {missing}")
#     return df[REQUIRED_COLS].copy()


# def make_combined_text(row: pd.Series) -> str:
#     """
#     Combine journal name + special issue name + keywords into a single
#     embedding text.
#     """
#     parts = [
#         (row.get("Journal_Name") or ""),
#         (row.get("Special_Issue_Name") or ""),
#         (row.get("Special_Issue_keywords") or ""),
#     ]
#     return " ".join(p.strip() for p in parts if p.strip()).strip()


# def text_hash(text: str) -> str:
#     return hashlib.sha1(text.encode("utf-8")).hexdigest()


# def create_collection_if_not_exists(dim: int) -> None:
#     """
#     Ensure Qdrant collection exists with cosine distance. If not, create it.
#     """
#     existing = qdrant_client.get_collections().collections
#     names = [c.name for c in existing]
#     if QDRANT_COLLECTION in names:
#         return

#     vector_params = rest_models.VectorParams(
#         size=dim,
#         distance=rest_models.Distance.COSINE,
#     )
#     print(f"📦 Creating Qdrant collection '{QDRANT_COLLECTION}' (dim={dim})...")
#     qdrant_client.recreate_collection(
#         collection_name=QDRANT_COLLECTION,
#         vectors_config=vector_params,
#     )
#     print("✅ Collection created.")


# def get_existing_hashes(ids: List[str]) -> Dict[str, str]:
#     """
#     Retrieve existing 'text_hash' payload for given IDs from Qdrant.
#     """
#     existing: Dict[str, str] = {}
#     if not ids:
#         return existing

#     BATCH = 256
#     for i in range(0, len(ids), BATCH):
#         batch_ids = ids[i : i + BATCH]
#         resp = qdrant_client.retrieve(
#             collection_name=QDRANT_COLLECTION,
#             ids=batch_ids,
#             with_payload=True,
#             with_vectors=False,
#         )
#         for point in resp:
#             payload = point.payload or {}
#             if "text_hash" in payload:
#                 existing[str(point.id)] = payload["text_hash"]
#     return existing


# def upsert_dataframe(df: pd.DataFrame, batch_size: int = 128) -> None:
#     """
#     Main ingestion pipeline:
#       - build combined_text
#       - compute hash
#       - only embed & upsert new/changed rows
#     """
#     if df.empty:
#         print("⚠️ DataFrame is empty. Nothing to ingest.")
#         return

#     df = df.copy()
#     df["_id"] = df["_id"].astype(str)
#     df["combined_text"] = df.apply(make_combined_text, axis=1)
#     df["text_hash"] = df["combined_text"].apply(text_hash)

#     # Determine embedding dimension using a sample text
#     sample_text = df["combined_text"].iloc[0]
#     sample_emb = embedding_model.embed_query(sample_text)
#     dim = len(sample_emb)

#     create_collection_if_not_exists(dim)

#     ids = df["_id"].tolist()
#     existing_hashes = get_existing_hashes(ids)

#     to_upsert_rows = [
#         row
#         for _, row in df.iterrows()
#         if existing_hashes.get(row["_id"]) != row["text_hash"]
#     ]

#     print(f"📊 Total rows: {len(df)} | To upsert: {len(to_upsert_rows)}")

#     for i in range(0, len(to_upsert_rows), batch_size):
#         batch_rows = to_upsert_rows[i : i + batch_size]
#         texts = [r["combined_text"] for r in batch_rows]

#         embeddings = embedding_model.embed_documents(texts)

#         points = []
#         for r, emb in zip(batch_rows, embeddings):
#             payload = {
#                 "_id": r["_id"],
#                 "Journal_Name": r["Journal_Name"],
#                 "Special_Issue_Name": r["Special_Issue_Name"],
#                 "Special_Issue_keywords": r["Special_Issue_keywords"],
#                 "combined_text": r["combined_text"],
#                 "text_hash": r["text_hash"],
#             }
#             point = rest_models.PointStruct(
#                 id=r["_id"],
#                 vector=list(map(float, emb)),
#                 payload=payload,
#             )
#             points.append(point)

#         qdrant_client.upsert(collection_name=QDRANT_COLLECTION, points=points)
#         print(f"   ✅ Upserted {len(points)} points (batch {i//batch_size + 1})")
#         time.sleep(0.1)  # polite to API

#     print("🎉 Ingestion / upsert complete.")


# def ingestion_job() -> None:
#     """
#     Background ingestion job.
#     This is what FastAPI will call via BackgroundTasks.
#     """
#     try:
#         print("\n🚀 Starting ingestion job (background)...")
#         df = fetch_journal_data()
#         upsert_dataframe(df)
#         print("✅ Ingestion job finished.")
#     except Exception as e:
#         # In production, you might log this to a file or monitoring system
#         print(f"❌ Ingestion job failed: {e}")


# app/ingestion.py

import time
import hashlib
import uuid
from typing import List, Dict

import pandas as pd
from qdrant_client.http import models as rest_models

from app.config import QDRANT_COLLECTION, CSV_FALLBACK_PATH
from app.embeddings import embedding_model
from app.qdrant_client import client as qdrant_client


REQUIRED_COLS = ["_id", "Journal_Name", "Special_Issue_Name", "Special_Issue_keywords"]


# ============================================================
# 1️⃣  FETCH DATAFRAME  (TEMP: CSV — later PostgreSQL)
# ============================================================
def fetch_journal_data() -> pd.DataFrame:
    """
    PRODUCTION NOTE:
        Replace CSV with your PostgreSQL function:
            df = get_journal_df()
            return df[REQUIRED_COLS].copy()
    """
    df = pd.read_csv(CSV_FALLBACK_PATH, dtype=str).fillna("")
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in data: {missing}")
    return df[REQUIRED_COLS].copy()


# ============================================================
# 2️⃣  TEXT FUSION (same logic as your old version)
# ============================================================
def make_combined_text(row: pd.Series) -> str:
    parts = [
        (row.get("Journal_Name") or ""),
        (row.get("Special_Issue_Name") or ""),
        (row.get("Special_Issue_keywords") or "")
    ]
    return " ".join(p.strip() for p in parts if p.strip()).strip()


# ============================================================
# 3️⃣  HASH for change detection (same logic)
# ============================================================
def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


# ============================================================
# 4️⃣ UUID conversion — FIXES QDRANT ERROR
# ============================================================
def make_uuid(id_str: str) -> str:
    """
    Converts Mongo-style IDs (24 hex chars) to deterministic UUID5.
    This makes the ID Qdrant-compatible.
    """
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, id_str))


# ============================================================
# 5️⃣  COLLECTION CREATION (same logic, slightly improved)
# ============================================================
def create_collection_if_not_exists(dim: int) -> None:
    existing = qdrant_client.get_collections().collections
    names = [c.name for c in existing]

    if QDRANT_COLLECTION in names:
        return

    print(f"📦 Creating Qdrant collection '{QDRANT_COLLECTION}' (dim={dim})...")
    qdrant_client.recreate_collection(
        collection_name=QDRANT_COLLECTION,
        vectors_config=rest_models.VectorParams(
            size=dim,
            distance=rest_models.Distance.COSINE
        ),
    )
    print("✅ Collection created.")


# ============================================================
# 6️⃣  RETRIEVE EXISTING HASHES (same logic)
# ============================================================
def get_existing_hashes(uuid_ids: List[str]) -> Dict[str, str]:
    existing = {}

    if not uuid_ids:
        return existing

    BATCH = 256
    for i in range(0, len(uuid_ids), BATCH):
        subset = uuid_ids[i:i + BATCH]

        resp = qdrant_client.retrieve(
            collection_name=QDRANT_COLLECTION,
            ids=subset,
            with_payload=True,
            with_vectors=False,
        )

        for point in resp:
            payload = point.payload or {}
            if "text_hash" in payload:
                existing[str(point.id)] = payload["text_hash"]

    return existing


# ============================================================
# 7️⃣  UPSERT LOGIC (same as old, now uses UUID)
# ============================================================
def upsert_dataframe(df: pd.DataFrame, batch_size: int = 128) -> None:

    if df.empty:
        print("⚠️ DataFrame is empty. Nothing to ingest.")
        return

    df = df.copy()
    df["_id"] = df["_id"].astype(str)
    df["combined_text"] = df.apply(make_combined_text, axis=1)
    df["text_hash"] = df["combined_text"].apply(text_hash)

    # Get embedding dimension
    sample_text = df["combined_text"].iloc[0]
    dim = len(embedding_model.embed_query(sample_text))

    create_collection_if_not_exists(dim)

    # Convert Mongo IDs → UUID5 (required fix)
    df["uuid"] = df["_id"].apply(make_uuid)

    existing_hashes = get_existing_hashes(df["uuid"].tolist())

    to_upsert_rows = [
        row for _, row in df.iterrows()
        if existing_hashes.get(row["uuid"]) != row["text_hash"]
    ]

    print(f"📊 Total rows: {len(df)} | To upsert: {len(to_upsert_rows)}")

    # -----------------------
    # Batch-upsert
    # -----------------------
    for i in range(0, len(to_upsert_rows), batch_size):
        batch_rows = to_upsert_rows[i:i + batch_size]

        texts = [r["combined_text"] for r in batch_rows]
        embeddings = embedding_model.embed_documents(texts)

        points = []
        for r, emb in zip(batch_rows, embeddings):
            metadata = {
                "_id": r["_id"],   # Keep original ID for retrieval
                "Journal_Name": r["Journal_Name"],
                "Special_Issue_Name": r["Special_Issue_Name"],
                "Special_Issue_keywords": r["Special_Issue_keywords"],
                "combined_text": r["combined_text"],
                "text_hash": r["text_hash"],
            }

            points.append(
                rest_models.PointStruct(
                    id=r["uuid"],                   # MUST be Qdrant-compatible UUID
                    vector=list(map(float, emb)),
                    payload=metadata
                )
            )

        qdrant_client.upsert(
            collection_name=QDRANT_COLLECTION,
            points=points
        )

        print(f"   ✅ Upserted {len(points)} points (batch {i//batch_size + 1})")
        time.sleep(0.1)

    print("🎉 Ingestion / upsert complete.")


# ============================================================
# 8️⃣  ENTRY POINT FOR FASTAPI BACKGROUND TASK
# ============================================================
def ingestion_job() -> None:
    try:
        print("\n🚀 Starting ingestion...")
        df = fetch_journal_data()
        upsert_dataframe(df)
        print("✅ Ingestion job finished.\n")
    except Exception as e:
        print(f"❌ Ingestion job failed: {e}")
