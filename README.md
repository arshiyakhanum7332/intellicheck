# IntelliCheck – Document Similarity & Plagiarism Detection System

IntelliCheck is an academic project designed to identify similarities between documents and text using Natural Language Processing (NLP) and machine learning techniques.

The system analyses uploaded documents, extracts their text, compares content, and generates similarity results to help users identify potentially duplicated or closely related content.

## 🎯 Project Objective

The main objective of IntelliCheck is to make document comparison easier by combining traditional text similarity techniques with semantic analysis.

## ✨ Key Features

- **Document Upload:** Accepts PDF, DOCX and TXT files.
- **Text Extraction:** Extracts readable text from uploaded documents.
- **Document Comparison:** Compares two documents to identify similarities.
- **Text Editor Comparison:** Allows direct comparison of two text inputs.
- **TF-IDF Analysis:** Measures textual similarity using TF-IDF and cosine similarity.
- **Semantic Analysis:** Uses Sentence Transformers to identify meaning-based similarities.
- **Sentence Matching:** Identifies exact and similar sentences.
- **Comparison History:** Stores and retrieves previous comparison results.
- **User Settings:** Supports user preferences and theme settings.
- **Feedback System:** Allows users to submit ratings and feedback.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| MongoDB | Database |
| Scikit-learn | TF-IDF and cosine similarity |
| Sentence Transformers | Semantic similarity analysis |
| PyPDF | PDF text extraction |
| python-docx | DOCX text extraction |
| Pydantic | Data validation |

## 🧠 How It Works

1. The user uploads two documents or enters text into the comparison editor.
2. The backend extracts and processes the text.
3. TF-IDF and cosine similarity are used to calculate textual similarity.
4. Sentence Transformers are used for semantic similarity analysis.
5. The system identifies matching and similar sentences.
6. Comparison results and related records are saved through the database integration.
7. The comparison results are returned through the API.

## 🔌 Backend API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Checks backend status |
| POST | `/upload` | Uploads and extracts document text |
| POST | `/compare` | Compares two uploaded documents |
| POST | `/compare-text` | Compares two text inputs |
| GET | `/history` | Retrieves comparison history |
| GET | `/settings` | Retrieves user settings |
| PUT | `/settings` | Updates user settings |
| POST | `/feedback` | Submits user feedback |

## 📂 Project Structure

The backend contains the main API implementation and supporting modules.

```text
IntelliCheck/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   └── other supporting modules
│
└── README.md
```

*Note: This is a simplified overview. The actual project contains additional files and modules.*

## 🚀 Running the Backend

### Prerequisites

- Python 3.10 or later
- MongoDB connection
- pip package manager

### Installation

Clone the repository:

```bash
git clone YOUR_REPOSITORY_URL
```

Navigate to the backend directory:

```bash
cd IntelliCheck/backend
```

Install the required dependencies:

```bash
pip install fastapi uvicorn python-multipart pymongo pypdf python-docx scikit-learn sentence-transformers
```

Configure the MongoDB connection using the database configuration module.

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

*Note: The backend requires the project's supporting Python modules and a working MongoDB configuration. The installation commands may need adjustment to match the actual project dependencies.*

## 👩‍💻 My Contribution

I contributed to the backend development of IntelliCheck as part of an academic team project.

My involvement included:

- Working with Python and FastAPI.
- Using AI assistance and guidance during backend implementation.
- Working with document upload and text extraction functionality.
- Understanding and working with API endpoints.
- Exploring TF-IDF and cosine similarity.
- Working with semantic similarity using Sentence Transformers.
- Learning backend integration and debugging.

**Team Contributions:** MongoDB database implementation was handled by another team member. The project was developed collaboratively, with responsibilities divided among team members.

## 📚 What I Learned

Through this project, I gained exposure to:

- Backend development using Python and FastAPI.
- REST API concepts and implementation.
- Document processing and text extraction.
- Text similarity and NLP techniques.
- Working with AI-assisted development.
- Debugging and understanding application workflows.
- Team collaboration in academic software development.

## 🔮 Future Enhancements

- Improve similarity detection accuracy.
- Add more document formats.
- Enhance the reporting system.
- Improve text matching and analysis.
- Explore AI-powered features.

## ⚠️ Disclaimer

Similarity scores indicate textual or semantic similarity and should not be treated as definitive proof of plagiarism. Results require human review and appropriate academic context.

## 🎓 Project Information

**Project:** IntelliCheck  
**Category:** Academic Software Development Project  
**Domain:** Backend Development, NLP and Document Analysis  
**Language:** Python  
**Framework:** FastAPI

---

*Developed as part of an academic team project.*
