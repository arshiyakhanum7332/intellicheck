
from datetime import datetime, timezone
import io
import re

from typing import Literal
from bson import ObjectId
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pypdf import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

from database import (
    users,
    documents,
    comparisons,
    reports,
    matches,
    user_settings,
    feedback
)


app = FastAPI(title="IntelliCheck API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

semantic_model = None


# ============================================================
# TEXT EDITOR REQUEST MODEL
# ============================================================

class TextComparisonRequest(BaseModel):
    text1: str = Field(..., min_length=1, max_length=100000)
    text2: str = Field(..., min_length=1, max_length=100000)


# ============================================================
# DATABASE HELPERS
# ============================================================

def save_document_record(user_id, filename, file_data):
    document_record = {
        "user_id": user_id,
        "file_name": filename,
        "file_path": None,
        "file_type": (
            filename.rsplit(".", 1)[-1].lower()
            if "." in filename else "unknown"
        ),
        "file_size": len(file_data),
        "status": "processed",
        "uploaded_at": datetime.now(timezone.utc)
    }

    result = documents.insert_one(document_record)
    return result.inserted_id


def save_comparison_record(user_id, document1_id, document2_id):
    comparison_record = {
        "user_id": user_id,
        "document1_id": document1_id,
        "document2_id": document2_id,
        "status": "completed",
        "created_at": datetime.now(timezone.utc)
    }

    result = comparisons.insert_one(comparison_record)
    return result.inserted_id


def get_severity(similarity):
    if similarity >= 90:
        return "high"
    elif similarity >= 80:
        return "medium"
    return "low"


def get_risk_level(similarity):
    if similarity >= 60:
        return "High"
    elif similarity >= 30:
        return "Medium"
    return "Low"


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():
    return {
        "message": "IntelliCheck Backend is running!",
        "status": "active",
        "features": [
            "Document Upload",
            "PDF, DOCX and TXT Extraction",
            "Document Comparison",
            "Text Editor Comparison",
            "TF-IDF Similarity",
            "Semantic Similarity",
            "Sentence Matching",
            "Comparison History"
        ]
    }


# ============================================================
# SEMANTIC AI MODEL
# ============================================================

def get_semantic_model():
    global semantic_model

    if semantic_model is None:
        semantic_model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

    return semantic_model


# ============================================================
# TEXT EXTRACTION
# ============================================================

def extract_text(file_data, filename):
    filename = (filename or "").lower()

    if filename.endswith(".txt"):
        return file_data.decode(
            "utf-8",
            errors="ignore"
        )

    elif filename.endswith(".pdf"):
        try:
            pdf = PdfReader(io.BytesIO(file_data))
            text = ""

            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

            return text

        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Could not read PDF file: {str(e)}"
            )

    elif filename.endswith(".docx"):
        try:
            document = Document(io.BytesIO(file_data))

            return "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Could not read DOCX file: {str(e)}"
            )

    else:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. Please upload TXT, PDF, or DOCX."
            )
        )


# ============================================================
# SENTENCE SPLITTER
# ============================================================

def split_sentences(text):
    sentences = re.split(
        r"(?<=[.!?])\s+",
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


# ============================================================
# EXACT SENTENCE MATCHING
# ============================================================

def find_matching_sentences(text1, text2):
    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    normalized2 = {
        sentence.lower(): sentence
        for sentence in sentences2
    }

    matching_sentences = []

    for sentence in sentences1:
        if sentence.lower() in normalized2:
            matching_sentences.append(sentence)

    return matching_sentences, sentences1, sentences2


# ============================================================
# TF-IDF SENTENCE SIMILARITY
# ============================================================

def find_similar_sentences(text1, text2, threshold=0.50):
    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    if not sentences1 or not sentences2:
        return []

    all_sentences = sentences1 + sentences2

    try:
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform(all_sentences)

    except ValueError:
        return []

    vectors1 = vectors[:len(sentences1)]
    vectors2 = vectors[len(sentences1):]

    similarity_matrix = cosine_similarity(
        vectors1,
        vectors2
    )

    similar_sentences = []

    for i, sentence1 in enumerate(sentences1):
        for j, sentence2 in enumerate(sentences2):
            similarity = float(similarity_matrix[i][j])

            if similarity >= threshold:
                similar_sentences.append({
                    "sentence_file1": sentence1,
                    "sentence_file2": sentence2,
                    "similarity_percentage": round(
                        similarity * 100, 2
                    )
                })

    return similar_sentences


# ============================================================
# SEMANTIC / MEANING-BASED SENTENCE SIMILARITY
# ============================================================

def find_semantic_similar_sentences(
    text1,
    text2,
    threshold=0.70
):
    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    if not sentences1 or not sentences2:
        return []

    model = get_semantic_model()

    embeddings1 = model.encode(sentences1)
    embeddings2 = model.encode(sentences2)

    similarity_matrix = cosine_similarity(
        embeddings1,
        embeddings2
    )

    semantic_matches = []

    for i, sentence1 in enumerate(sentences1):
        best_index = int(
            similarity_matrix[i].argmax()
        )

        similarity = float(
            similarity_matrix[i][best_index]
        )

        if similarity >= threshold:
            semantic_matches.append({
                "sentence_file1": sentence1,
                "sentence_file2": sentences2[best_index],
                "semantic_similarity_percentage": round(
                    similarity * 100, 2
                )
            })

    return semantic_matches


# ============================================================
# DOCUMENT-LEVEL SEMANTIC SIMILARITY
# ============================================================

def calculate_semantic_document_similarity(text1, text2):
    model = get_semantic_model()

    embeddings = model.encode([text1, text2])

    similarity = float(
        cosine_similarity(
            embeddings[0:1],
            embeddings[1:2]
        )[0][0]
    )

    return round(similarity * 100, 2)


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...)
):
    try:
        file_data = await file.read()
        text = extract_text(file_data, file.filename)

    finally:
        await file.close()

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="The uploaded document contains no readable text."
        )

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "message": "Document uploaded and text extracted successfully!",
        "character_count": len(text),
        "text": text
    }


# ============================================================
# COMPARE DOCUMENTS AND SAVE RESULTS
# ============================================================

@app.post("/compare")
async def compare_documents(
    file1: UploadFile = File(...),
    file2: UploadFile = File(...),
    user_id: str = Form(...)
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID."
        )

    user_object_id = ObjectId(user_id)

    user = users.find_one({"_id": user_object_id})

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    try:
        file1_data = await file1.read()
        file2_data = await file2.read()

        filename1 = file1.filename or "document1"
        filename2 = file2.filename or "document2"

    finally:
        await file1.close()
        await file2.close()

    text1 = extract_text(file1_data, filename1)
    text2 = extract_text(file2_data, filename2)

    if not text1.strip():
        raise HTTPException(
            status_code=400,
            detail=f"{filename1} contains no readable text."
        )

    if not text2.strip():
        raise HTTPException(
            status_code=400,
            detail=f"{filename2} contains no readable text."
        )

    try:
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform([text1, text2])

        similarity = float(
            cosine_similarity(
                vectors[0:1],
                vectors[1:2]
            )[0][0]
        )

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=(
                "The documents do not contain enough usable text to compare."
            )
        )

    tfidf_similarity_percentage = round(
        similarity * 100, 2
    )

    (
        matching_sentences,
        sentences1,
        sentences2
    ) = find_matching_sentences(text1, text2)

    similar_sentences = find_similar_sentences(
        text1,
        text2
    )

    semantic_similarity_percentage = (
        calculate_semantic_document_similarity(
            text1,
            text2
        )
    )

    semantic_similar_sentences = (
        find_semantic_similar_sentences(
            text1,
            text2
        )
    )

    matched_file1_sentences = {
        item["sentence_file1"]
        for item in semantic_similar_sentences
    }

    sentence_coverage = round(
        len(matched_file1_sentences) / len(sentences1) * 100,
        2
    ) if sentences1 else 0.0

    semantic_scores = [
        item["semantic_similarity_percentage"]
        for item in semantic_similar_sentences
    ]

    sentence_similarity = round(
        sum(semantic_scores) / len(semantic_scores),
        2
    ) if semantic_scores else 0.0

    try:
        document1_id = save_document_record(
            user_object_id,
            filename1,
            file1_data
        )

        document2_id = save_document_record(
            user_object_id,
            filename2,
            file2_data
        )

        comparison_id = save_comparison_record(
            user_object_id,
            document1_id,
            document2_id
        )

        report_record = {
            "comparison_id": comparison_id,
            "overall_similarity": tfidf_similarity_percentage,
            "tfidf_similarity": tfidf_similarity_percentage,
            "semantic_similarity": semantic_similarity_percentage,
            "sentence_coverage": sentence_coverage,
            "sentence_similarity": sentence_similarity,
            "risk_level": get_risk_level(
                tfidf_similarity_percentage
            ),
            "created_at": datetime.now(timezone.utc)
        }

        report_result = reports.insert_one(report_record)
        report_id = report_result.inserted_id

        match_records = []

        for index, item in enumerate(semantic_similar_sentences):
            match_similarity = item[
                "semantic_similarity_percentage"
            ]

            match_records.append({
                "report_id": report_id,
                "original_text": item["sentence_file1"],
                "matched_text": item["sentence_file2"],
                "similarity": match_similarity,
                "match_type": "semantic",
                "severity": get_severity(match_similarity),
                "source_document": filename2,
                "sentence_number": index + 1,
                "created_at": datetime.now(timezone.utc)
            })

        if match_records:
            matches.insert_many(match_records)

    except Exception as e:
        print("MongoDB save failed:", repr(e))

        raise HTTPException(
            status_code=500,
            detail=(
                "Comparison was calculated, but saving the results "
                "to MongoDB failed. Check the backend terminal."
            )
        )

    return {
        "file1": filename1,
        "file2": filename2,
        "similarity_percentage": tfidf_similarity_percentage,
        "tfidf_similarity_percentage": tfidf_similarity_percentage,
        "semantic_similarity_percentage": semantic_similarity_percentage,
        "total_sentences_file1": len(sentences1),
        "total_sentences_file2": len(sentences2),
        "matching_count": len(matching_sentences),
        "matching_sentences": matching_sentences,
        "similar_sentences": similar_sentences,
        "semantic_similar_sentences": semantic_similar_sentences,
        "sentence_coverage": sentence_coverage,
        "sentence_similarity": sentence_similarity,
        "database_records": {
            "document1_id": str(document1_id),
            "document2_id": str(document2_id),
            "comparison_id": str(comparison_id),
            "report_id": str(report_id),
            "saved_match_count": len(match_records)
        },
        "message": "Documents compared and results saved successfully!"
    }


# ============================================================
# TEXT EDITOR COMPARISON
# ============================================================

@app.post("/compare-text")
def compare_text(request: TextComparisonRequest):

    text1 = request.text1.strip()
    text2 = request.text2.strip()

    if not text1 or not text2:
        raise HTTPException(
            status_code=400,
            detail="Please enter text in both editor boxes."
        )

    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    try:
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform([text1, text2])

        similarity = float(
            cosine_similarity(
                vectors[0:1],
                vectors[1:2]
            )[0][0]
        )

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Not enough usable text to compare."
        )

    tfidf_percentage = round(similarity * 100, 2)

    matching_sentences, _, _ = find_matching_sentences(
        text1, text2
    )

    similar_sentences = find_similar_sentences(
        text1, text2
    )

    try:
        semantic_percentage = (
            calculate_semantic_document_similarity(
                text1, text2
            )
        )

        semantic_matches = (
            find_semantic_similar_sentences(
                text1, text2
            )
        )

    except Exception as e:
        print("Semantic comparison failed:", repr(e))
        semantic_percentage = None
        semantic_matches = []

    matched_sentences = {
        item["sentence_file1"]
        for item in semantic_matches
    }

    coverage = round(
        len(matched_sentences) / len(sentences1) * 100,
        2
    ) if sentences1 else 0.0

    scores = [
        item["semantic_similarity_percentage"]
        for item in semantic_matches
    ]

    average_similarity = round(
        sum(scores) / len(scores), 2
    ) if scores else 0.0

    return {
        "file1": "Text Editor 1",
        "file2": "Text Editor 2",
        "similarity_percentage": tfidf_percentage,
        "tfidf_similarity_percentage": tfidf_percentage,
        "semantic_similarity_percentage": semantic_percentage,
        "total_sentences_file1": len(sentences1),
        "total_sentences_file2": len(sentences2),
        "matching_count": len(matching_sentences),
        "matching_sentences": matching_sentences,
        "similar_sentences": similar_sentences,
        "semantic_similar_sentences": semantic_matches,
        "sentence_coverage": coverage,
        "sentence_similarity": average_similarity,
        "risk_level": get_risk_level(tfidf_percentage),
        "message": "Text comparison completed successfully!"
    }


# ============================================================
# SAVED COMPARISON HISTORY
# ============================================================

@app.get("/history")
def get_comparison_history(user_id: str, limit: int = 20):

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID."
        )

    user_object_id = ObjectId(user_id)

    if users.find_one({"_id": user_object_id}) is None:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    limit = max(1, min(limit, 50))

    saved_comparisons = list(
        comparisons.find({"user_id": user_object_id})
        .sort("created_at", -1)
        .limit(limit)
    )

    history = []

    for comparison in saved_comparisons:

        document1 = documents.find_one({
            "_id": comparison.get("document1_id")
        })

        document2 = documents.find_one({
            "_id": comparison.get("document2_id")
        })

        report = reports.find_one({
            "comparison_id": comparison["_id"]
        })

        if document1 is None or document2 is None or report is None:
            continue

        report_id = report["_id"]

        saved_matches = list(
            matches.find({"report_id": report_id})
            .sort("sentence_number", 1)
        )

        created_at = comparison.get("created_at")

        history.append({
            "comparison_id": str(comparison["_id"]),
            "report_id": str(report_id),
            "file1": document1.get("file_name", "Unknown file"),
            "file2": document2.get("file_name", "Unknown file"),
            "overall_similarity": report.get("overall_similarity", 0),
            "tfidf_similarity": report.get("tfidf_similarity", 0),
            "semantic_similarity": report.get("semantic_similarity", 0),
            "risk_level": report.get("risk_level", "Unknown"),
            "status": comparison.get("status", "completed"),
            "created_at": (
                created_at.isoformat() if created_at else None
            ),
            "matches": [
                {
                    "original_text": item.get("original_text", ""),
                    "matched_text": item.get("matched_text", ""),
                    "similarity": item.get("similarity", 0),
                    "match_type": item.get("match_type", "unknown")
                }
                for item in saved_matches
            ]
        })

    return {
        "count": len(history),
        "history": history
    }

# ============================================================
# SETTINGS AND FEEDBACK API
# ============================================================

class SettingsUpdate(BaseModel):
    user_id: str

    newsletter_subscribe: bool = False
    keep_background: bool = False
    show_applications_bar: bool = False
    allow_comments: bool = False

    font_size: Literal["small", "medium", "large"] = "medium"
    theme: Literal["violet", "teal", "blue", "pink", "orange"] = "violet"


class FeedbackCreate(BaseModel):
    user_id: str
    rating: int = Field(ge=1, le=5)
    category: str = Field(default="General", max_length=80)
    message: str = Field(default="", max_length=3000)


# Validate user ID
def validate_intellicheck_user(user_id: str):

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID."
        )

    user_object_id = ObjectId(user_id)

    user = users.find_one({"_id": user_object_id})

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    return user_object_id


# GET SETTINGS
@app.get("/settings")
def get_user_settings(user_id: str):

    user_object_id = validate_intellicheck_user(user_id)

    saved = user_settings.find_one({
        "user_id": user_object_id
    })

    settings = {
        "newsletter_subscribe": False,
        "keep_background": False,
        "show_applications_bar": False,
        "allow_comments": False,
        "font_size": "medium",
        "theme": "violet"
    }

    if saved:
        for key in settings:
            if key in saved:
                settings[key] = saved[key]

    return {"settings": settings}


# UPDATE SETTINGS
@app.put("/settings")
def update_user_settings(payload: SettingsUpdate):

    user_object_id = validate_intellicheck_user(payload.user_id)

    values = payload.dict(exclude={"user_id"})

    values["updated_at"] = datetime.now(timezone.utc)

    user_settings.update_one(
        {"user_id": user_object_id},
        {
            "$set": values,
            "$setOnInsert": {
                "user_id": user_object_id,
                "created_at": datetime.now(timezone.utc)
            }
        },
        upsert=True
    )

    returned_settings = {
        key: value
        for key, value in values.items()
        if key != "updated_at"
    }

    return {
        "message": "Settings saved successfully.",
        "settings": returned_settings
    }


# SUBMIT FEEDBACK
@app.post("/feedback", status_code=201)
def submit_feedback(payload: FeedbackCreate):

    user_object_id = validate_intellicheck_user(payload.user_id)

    feedback_record = {
        "user_id": user_object_id,
        "rating": payload.rating,
        "category": payload.category.strip() or "General",
        "message": payload.message.strip(),
        "created_at": datetime.now(timezone.utc)
    }

    result = feedback.insert_one(feedback_record)

    return {
        "message": "Thank you! Your feedback has been saved.",
        "feedback_id": str(result.inserted_id)
    }
