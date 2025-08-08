from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal
from pymongo import MongoClient
from bson import ObjectId
import os
from datetime import datetime

app = FastAPI()

# Allow frontend to talk to backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://vasu_27:vasu2662@timecapsule.ih7ckce.mongodb.net/?retryWrites=true&w=majority&appName=timecapsule")
client = MongoClient(MONGO_URI)
db = client["timecapsule"]
capsules_collection = db["capsule"]

# -----------------
# Models
# -----------------
class CapsuleBase(BaseModel):
    title: str
    message: str
    openDate: str  # ISO date
    mood: Literal["hopeful", "grateful", "excited", "nostalgic", "dreamy"]
    color: Literal["blue", "pink", "green", "orange", "purple"]

class CapsuleCreate(CapsuleBase):
    pass  # No id, createdAt, or isLocked from client

class Capsule(CapsuleBase):
    id: str
    createdAt: str
    isLocked: bool

# -----------------
# Routes
# -----------------
@app.get("/")
def read_root():
    return {"message": "Time Capsule API is running"}

@app.post("/capsules", response_model=Capsule)
def create_capsule(capsule: CapsuleCreate):
    now_iso = datetime.utcnow().isoformat()
    new_doc = {
        "title": capsule.title,
        "message": capsule.message,
        "openDate": capsule.openDate,
        "mood": capsule.mood,
        "color": capsule.color,
        "createdAt": now_iso,
        "isLocked": True  # default when created
    }
    result = capsules_collection.insert_one(new_doc)
    created_capsule = capsules_collection.find_one({"_id": result.inserted_id})
    return mongo_to_capsule(created_capsule)

@app.get("/capsules", response_model=list[Capsule])
def get_capsules():
    docs = capsules_collection.find()
    return [mongo_to_capsule(doc) for doc in docs]

@app.delete("/capsules/{capsule_id}")
def delete_capsule(capsule_id: str):
    result = capsules_collection.delete_one({"_id": ObjectId(capsule_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Capsule not found")
    return {"message": "Capsule deleted"}

# -----------------
# Helpers
# -----------------
def mongo_to_capsule(doc) -> Capsule:
    return Capsule(
        id=str(doc["_id"]),
        title=doc["title"],
        message=doc["message"],
        openDate=doc["openDate"],
        mood=doc["mood"],
        color=doc["color"],
        createdAt=doc["createdAt"],
        isLocked=doc["isLocked"]
    )
