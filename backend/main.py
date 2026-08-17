from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os
import pdfplumber

from groq import Groq
from database import SessionLocal, engine, Base
from models import Resume, User
from auth import hash_password, verify_password, create_access_token

# AI Service
from ai_service import (
    ai_resume_analysis,
    generate_questions,
    ai_chatbot,
    build_resume
)

# -------------------------------
# App Init
# -------------------------------
app = FastAPI()

# -----------------------------
# GROQ CLIENT
# -----------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise Exception("❌ GROQ_API_KEY missing in .env")

client = Groq(api_key=GROQ_API_KEY)


# -------------------------------
# CORS
# -------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------
# DB Init
# -------------------------------
Base.metadata.create_all(bind=engine)

# -------------------------------
# Upload Folder
# -------------------------------
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -------------------------------
# DB Dependency
# -------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -------------------------------
# Home
# -------------------------------
@app.get("/")
def home():
    return {"message": "🔥 AI Resume SaaS Running"}

# =====================================================
# 🔐 AUTH APIs
# =====================================================

@app.post("/register")
def register(email: str, password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if user:
        raise HTTPException(status_code=400, detail="Email already exists")

    new_user = User(
        email=email,
        password=hash_password(password)
    )

    db.add(new_user)
    db.commit()

    return {"message": "User registered successfully"}


@app.post("/login")
def login(email: str, password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.email})

    return {
        "access_token": token,
        "token_type": "bearer"
    }

# =====================================================
# 📄 UTIL: Extract Text
# =====================================================

def extract_text(file_path):
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                if page.extract_text():
                    text += page.extract_text() + " "
    except Exception as e:
        print("PDF Error:", e)
    return text

# =====================================================
# 📤 SINGLE UPLOAD
# =====================================================

@app.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(path, "wb") as f:
        f.write(await file.read())

    return {"message": "Uploaded", "filename": file.filename}

# =====================================================
# 🤖 SINGLE ANALYZE (AI)
# =====================================================

@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    job_desc: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # ✅ Validate inputs
        if not file:
            raise HTTPException(status_code=400, detail="File is required")

        if not job_desc:
            raise HTTPException(status_code=400, detail="Job description is required")

        # ✅ Save file
        path = os.path.join(UPLOAD_FOLDER, file.filename)

        with open(path, "wb") as f:
            content = await file.read()
            if not content:
                raise HTTPException(status_code=400, detail="Empty file uploaded")
            f.write(content)

        # ✅ Extract text
        text = extract_text(path)

        if not text or len(text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Could not extract text from resume")

        text = text[:3000]  # limit for AI

        # ✅ AI processing
        ai_result = ai_resume_analysis(text, job_desc)

        # ✅ Safe score extraction
        score = 0
        if isinstance(ai_result, dict):
            score = ai_result.get("match_score", 0)

        # ✅ Save to DB
        resume = Resume(
            filename=file.filename,
            skills="AI Generated",
            score=score,
            job_description=job_desc
        )

        db.add(resume)
        db.commit()
        db.refresh(resume)

        return {
            "id": resume.id,
            "analysis": ai_result
        }

    except HTTPException as e:
        raise e

    except Exception as e:
        print("🔥 ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))

# =====================================================
# 📂 BULK ANALYZE + RANKING
# =====================================================

@app.post("/bulk-analyze")
async def bulk_analyze(
    files: list[UploadFile] = File(...),
    job_desc: str = Form(...),
    db: Session = Depends(get_db)
):
    results = []

    for file in files:
        path = os.path.join(UPLOAD_FOLDER, file.filename)

        with open(path, "wb") as f:
            f.write(await file.read())

        text = extract_text(path)[:3000]

        ai_result = ai_resume_analysis(text, job_desc)

        score = ai_result.get("match_score", 0)

        resume = Resume(
            filename=file.filename,
            score=score,
            skills="AI",
            job_description=job_desc
        )

        db.add(resume)
        db.commit()

        results.append({
            "filename": file.filename,
            "score": score,
            "decision": ai_result.get("decision")
        })

    # 🔥 Ranking
    results = sorted(results, key=lambda x: x["score"], reverse=True)

    return {"ranking": results}

# =====================================================
# 🤖 INTERVIEW QUESTIONS
# =====================================================

@app.post("/interview-questions")
async def interview_questions(
    resume_text: str = Form(...),
    job_desc: str = Form(...)
):
    questions = generate_questions(resume_text, job_desc)

    return {"questions": questions}

# =====================================================
# 🤖 AI CHATBOT
# =====================================================

@app.post("/chatbot")
async def chatbot(query: str = Form(...)):
    response = ai_chatbot(query)

    return {"response": response}

# =====================================================
# 📄 AI RESUME BUILDER
# =====================================================

@app.post("/build-resume")
async def resume_builder(
    user_info: str = Form(...),
    job_desc: str = Form(...)
):
    resume = build_resume(user_info, job_desc)

    return {"resume": resume}

# =====================================================
# 📊 DASHBOARD DATA
# =====================================================

@app.get("/resumes")
def get_resumes(db: Session = Depends(get_db)):
    data = db.query(Resume).all()

    return [
        {
            "id": r.id,
            "filename": r.filename,
            "skills": r.skills,
            "score": r.score,
            "job_description": r.job_description
        }
        for r in data
    ]