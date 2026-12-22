from fastapi import FastAPI, UploadFile, File, HTTPException
from pypdf import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import io
import re


app = FastAPI(title="IntelliCheck API")


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():
    return {
        "message": "IntelliCheck Backend is running!"
    }


# ============================================================
# SEMANTIC AI MODEL
# ============================================================

semantic_model = None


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

    filename = filename.lower()

    # TXT
    if filename.endswith(".txt"):

        return file_data.decode(
            "utf-8",
            errors="ignore"
        )

    # PDF
    elif filename.endswith(".pdf"):

        try:

            pdf = PdfReader(
                io.BytesIO(file_data)
            )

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

    # DOCX
    elif filename.endswith(".docx"):

        try:

            document = Document(
                io.BytesIO(file_data)
            )

            return "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

        except Exception as e:

            raise HTTPException(
                status_code=400,
                detail=f"Could not read DOCX file: {str(e)}"
            )

    # Unsupported file
    else:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Please upload TXT, PDF, or DOCX."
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
# EXACT MATCHING SENTENCES
# ============================================================

def find_matching_sentences(
    text1,
    text2
):

    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    normalized2 = {
        sentence.lower(): sentence
        for sentence in sentences2
    }

    matching_sentences = []

    for sentence in sentences1:

        if sentence.lower() in normalized2:

            matching_sentences.append(
                sentence
            )

    return (
        matching_sentences,
        sentences1,
        sentences2
    )


# ============================================================
# TF-IDF SENTENCE SIMILARITY
# ============================================================

def find_similar_sentences(
    text1,
    text2,
    threshold=0.50
):

    sentences1 = split_sentences(text1)
    sentences2 = split_sentences(text2)

    if not sentences1 or not sentences2:
        return []

    all_sentences = (
        sentences1 + sentences2
    )

    vectorizer = TfidfVectorizer()

    vectors = vectorizer.fit_transform(
        all_sentences
    )

    vectors1 = vectors[
        :len(sentences1)
    ]

    vectors2 = vectors[
        len(sentences1):
    ]

    similarity_matrix = cosine_similarity(
        vectors1,
        vectors2
    )

    similar_sentences = []

    for i, sentence1 in enumerate(
        sentences1
    ):

        for j, sentence2 in enumerate(
            sentences2
        ):

            similarity = float(
                similarity_matrix[i][j]
            )

            if similarity >= threshold:

                similar_sentences.append({

                    "sentence_file1":
                        sentence1,

                    "sentence_file2":
                        sentence2,

                    "similarity_percentage":
                        float(
                            round(
                                similarity * 100,
                                2
                            )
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

    embeddings1 = model.encode(
        sentences1
    )

    embeddings2 = model.encode(
        sentences2
    )

    similarity_matrix = cosine_similarity(
        embeddings1,
        embeddings2
    )

    semantic_matches = []

    for i, sentence1 in enumerate(
        sentences1
    ):

        # Find the most similar sentence
        # from File 2

        best_index = int(
            similarity_matrix[i].argmax()
        )

        similarity = float(
            similarity_matrix[i][best_index]
        )

        if similarity >= threshold:

            semantic_matches.append({

                "sentence_file1":
                    sentence1,

                "sentence_file2":
                    sentences2[best_index],

                "semantic_similarity_percentage":
                    float(
                        round(
                            similarity * 100,
                            2
                        )
                    )
            })

    return semantic_matches


# ============================================================
# DOCUMENT-LEVEL SEMANTIC SIMILARITY
# ============================================================

def calculate_semantic_document_similarity(
    text1,
    text2
):

    model = get_semantic_model()

    embeddings = model.encode(
        [text1, text2]
    )

    similarity = float(
        cosine_similarity(
            embeddings[0:1],
            embeddings[1:2]
        )[0][0]
    )

    return float(
        round(
            similarity * 100,
            2
        )
    )


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...)
):

    file_data = await file.read()

    text = extract_text(
        file_data,
        file.filename
    )

    return {

        "filename":
            file.filename,

        "content_type":
            file.content_type,

        "message":
            "Document uploaded and text extracted successfully!",

        "character_count":
            len(text),

        "text":
            text
    }


# ============================================================
# COMPARE DOCUMENTS
# ============================================================

@app.post("/compare")
async def compare_documents(

    file1: UploadFile = File(...),

    file2: UploadFile = File(...)
):

    # --------------------------------------------------------
    # READ FILES
    # --------------------------------------------------------

    file1_data = await file1.read()

    file2_data = await file2.read()


    # --------------------------------------------------------
    # EXTRACT TEXT
    # --------------------------------------------------------

    text1 = extract_text(
        file1_data,
        file1.filename
    )

    text2 = extract_text(
        file2_data,
        file2.filename
    )


    # --------------------------------------------------------
    # CHECK EMPTY DOCUMENTS
    # --------------------------------------------------------

    if not text1.strip():

        raise HTTPException(
            status_code=400,
            detail=f"{file1.filename} contains no readable text."
        )

    if not text2.strip():

        raise HTTPException(
            status_code=400,
            detail=f"{file2.filename} contains no readable text."
        )


    # --------------------------------------------------------
    # TF-IDF DOCUMENT SIMILARITY
    # --------------------------------------------------------

    vectorizer = TfidfVectorizer()

    vectors = vectorizer.fit_transform(
        [text1, text2]
    )

    similarity = float(
        cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0]
    )

    tfidf_similarity_percentage = float(
        round(
            similarity * 100,
            2
        )
    )


    # --------------------------------------------------------
    # EXACT SENTENCE MATCHING
    # --------------------------------------------------------

    (
        matching_sentences,
        sentences1,
        sentences2
    ) = find_matching_sentences(
        text1,
        text2
    )


    # --------------------------------------------------------
    # TF-IDF SIMILAR SENTENCES
    # --------------------------------------------------------

    similar_sentences = find_similar_sentences(
        text1,
        text2
    )


    # --------------------------------------------------------
    # SEMANTIC DOCUMENT SIMILARITY
    # --------------------------------------------------------

    semantic_similarity_percentage = (
        calculate_semantic_document_similarity(
            text1,
            text2
        )
    )


    # --------------------------------------------------------
    # SEMANTIC SENTENCE SIMILARITY
    # --------------------------------------------------------

    semantic_similar_sentences = (
        find_semantic_similar_sentences(
            text1,
            text2
        )
    )


    # --------------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------------

    return {

        # File information
        "file1":
            file1.filename,

        "file2":
            file2.filename,


        # TF-IDF document score
        "similarity_percentage":
            tfidf_similarity_percentage,

        "tfidf_similarity_percentage":
            tfidf_similarity_percentage,


        # AI semantic document score
        "semantic_similarity_percentage":
            semantic_similarity_percentage,


        # Sentence counts
        "total_sentences_file1":
            len(sentences1),

        "total_sentences_file2":
            len(sentences2),


        # Exact matches
        "matching_count":
            len(matching_sentences),

        "matching_sentences":
            matching_sentences,


        # TF-IDF sentence matches
        "similar_sentences":
            similar_sentences,


        # AI semantic matches
        "semantic_similar_sentences":
            semantic_similar_sentences,


        "message":
            "Documents compared successfully!"
    }