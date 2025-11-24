# # app/models.py
# from pydantic import BaseModel
# from typing import Optional, List


# class IngestResponse(BaseModel):
#     status: str
#     details: Optional[str] = None


# class RecommendRequest(BaseModel):
#     title: str
#     top_n: int = 10


# class SpecialIssue(BaseModel):
#     _id: str
#     Journal_Name: str
#     Special_Issue_Name: str
#     Special_Issue_Keywords: str
#     Similarity_Score: float
#     Qdrant_id: Optional[str] = None


from pydantic import BaseModel
from typing import List

class IngestResponse(BaseModel):
    status: str
    details: str

class RecommendRequest(BaseModel):
    title: str
    top_k: int = 10

class SpecialIssue(BaseModel):
    _id: str
    Journal_Name: str
    Special_Issue_Name: str
    Special_Issue_keywords: str
    Similarity_Score: float
    Qdrant_id: str
