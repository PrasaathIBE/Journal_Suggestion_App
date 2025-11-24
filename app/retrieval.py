# # app/retrieval.py
# from typing import List, Dict

# from app.embeddings import embedding_model
# from app.qdrant_client import client as qdrant_client
# from app.config import QDRANT_COLLECTION


# def recommend_special_issues(title: str, top_n: int = 10) -> List[Dict]:
#     """
#     Query Qdrant by embedding the title and returning top_n matches.
#     """
#     title = title.strip()
#     if not title:
#         raise ValueError("Title cannot be empty.")

#     query_vector = embedding_model.embed_query(title)

#     hits = qdrant_client.search(
#         collection_name=QDRANT_COLLECTION,
#         query_vector=list(map(float, query_vector)),
#         limit=top_n,
#         with_payload=True,
#         with_vectors=False,
#     )

#     results: List[Dict] = []
#     for hit in hits:
#         payload = hit.payload or {}
#         results.append(
#             {
#                 "_id": str(payload.get("_id", hit.id)),
#                 "Journal_Name": payload.get("Journal_Name", ""),
#                 "Special_Issue_Name": payload.get("Special_Issue_Name", ""),
#                 "Special_Issue_Keywords": payload.get("Special_Issue_keywords", ""),
#                 "Similarity_Score": float(hit.score) if hasattr(hit, "score") else 0.0,
#                 "Qdrant_id": str(hit.id),
#             }
#         )
#     return results

# app/retrieval.py



# from typing import List, Dict
# from app.embeddings import embedding_model
# from app.qdrant_client import client as qdrant_client
# from app.config import QDRANT_COLLECTION


# def recommend_special_issues(title: str, top_n: int = 10) -> List[Dict]:
#     """
#     Query Qdrant by embedding the title and returning top_n matches.
#     Uses UUID stored in Qdrant, but returns ORIGINAL _id from payload.
#     """

#     title = title.strip()
#     if not title:
#         raise ValueError("Title cannot be empty.")

#     # 1️⃣ Embed query
#     query_vector = embedding_model.embed_query(title)

#     # 2️⃣ Search Qdrant
#     hits = qdrant_client.search(
#         collection_name=QDRANT_COLLECTION,
#         query_vector=list(map(float, query_vector)),
#         limit=top_n,
#         with_payload=True,
#         with_vectors=False,
#     )

#     # 3️⃣ Build API response
#     results: List[Dict] = []
#     for hit in hits:
#         payload = hit.payload or {}

#         results.append(
#             {
#                 # Return ORIGINAL Mongo-style ID (important)
#                 "_id": payload.get("_id"),

#                 "Journal_Name": payload.get("Journal_Name", ""),
#                 "Special_Issue_Name": payload.get("Special_Issue_Name", ""),
#                 "Special_Issue_Keywords": payload.get("Special_Issue_keywords", ""),

#                 # Qdrant returns vector similarity score (cosine)
#                 "Similarity_Score": float(hit.score),

#                 # Qdrant UUID (internal use only)
#                 "Qdrant_id": str(hit.id),
#             }
#         )

#     return results


# # app/retrieval.py
# from typing import List, Dict

# from app.embeddings import embedding_model
# from app.qdrant_client import client
# from app.config import QDRANT_COLLECTION
# from qdrant_client.http import models as rest_models


# def recommend_special_issues(title: str, top_k: int = 10) -> List[Dict]:
#     """
#     Query Qdrant with title embedding and return top_k special issues.
#     Uses the new Qdrant API: client.query_points(...)
#     """
#     title = title.strip()
#     if not title:
#         raise ValueError("Title cannot be empty.")

#     query_vector = embedding_model.embed_query(title)

#     # 🔥 New Qdrant API (works on Cloud)
#     response = client.query_points(
#         collection_name=QDRANT_COLLECTION,
#         query=query_vector,
#         limit=top_k,
#         with_payload=True,
#         with_vectors=False,
#     )

#     results: List[Dict] = []

#     for point in response.points:
#         payload = point.payload or {}
#         results.append(
#             {
#                 "_id": payload.get("_id", point.id),
#                 "Journal_Name": payload.get("Journal_Name", ""),
#                 "Special_Issue_Name": payload.get("Special_Issue_Name", ""),
#                 "Special_Issue_keywords": payload.get("Special_Issue_keywords", ""),
#                 "Similarity_Score": float(point.score),
#                 "Qdrant_id": point.id,
#             }
#         )

#     return results


from typing import List, Dict

from app.embeddings import embedding_model
from app.qdrant_client import client
from app.config import QDRANT_COLLECTION


def recommend_special_issues(title: str, top_n: int = 10) -> List[Dict]:

    title = title.strip()
    if not title:
        raise ValueError("Title cannot be empty.")

    query_vector = embedding_model.embed_query(title)

    response = client.query_points(
        collection_name=QDRANT_COLLECTION,
        query=query_vector,
        limit=top_n,
        with_payload=True,
        with_vectors=False,
    )

    results = []

    for point in response.points:
        payload = point.payload or {}

        results.append({
            "_id": payload.get("_id"),               # Always return your real ID
            "Journal_Name": payload.get("Journal_Name", ""),
            "Special_Issue_Name": payload.get("Special_Issue_Name", ""),
            "Special_Issue_keywords": payload.get("Special_Issue_keywords", ""),
            "Similarity_Score": float(point.score),
            "Qdrant_id": str(point.id),             # Qdrant UUID
        })

    return results
