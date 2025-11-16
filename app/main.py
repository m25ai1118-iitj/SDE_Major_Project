# main.py - simple FastAPI backend for learning sessions

from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import db as _db

# Make sure tables exist
_db.init_db()

app = FastAPI(title="Learning Pipeline MVP")


# -----------------------------
# Pydantic models
# -----------------------------
class StartSessionReq(BaseModel):
    user_name: str = Field(..., min_length=1, max_length=128)
    topic: str = Field(..., min_length=1, max_length=128)
    num_questions: int = Field(6, ge=1, le=50)


class QuestionOut(BaseModel):
    id: int
    text: str
    option_a: Optional[str]
    option_b: Optional[str]
    option_c: Optional[str]
    option_d: Optional[str]
    difficulty: Optional[str]


class StartSessionResp(BaseModel):
    session_id: int
    questions_pending: bool


class SubmitAnswer(BaseModel):
    question_id: int
    selected: str


class SubmitReq(BaseModel):
    session_id: int
    answers: List[SubmitAnswer]


# -----------------------------
# DB session dependency
# -----------------------------
def get_db():
    db = _db.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# API endpoints
# -----------------------------
@app.post("/start-session", response_model=StartSessionResp)
def start_session(req: StartSessionReq, db: Session = Depends(get_db)):
    """Create a new user session and generate questions immediately."""
    # find or create user
    user = db.query(_db.User).filter(_db.User.name == req.user_name).first()
    if user is None:
        user = _db.User(name=req.user_name)
        db.add(user)
        db.commit()
        db.refresh(user)

    # create session
    sess = _db.Session(user_id=user.id, topic=req.topic)
    db.add(sess)
    db.commit()
    db.refresh(sess)

    # generate questions synchronously
    generate_questions_inline(db, sess.id, req.num_questions)

    # questions are ready right away
    return {"session_id": sess.id, "questions_pending": False}


@app.get("/session/{session_id}", response_model=List[QuestionOut])
def get_session(session_id: int, db: Session = Depends(get_db)):
    """Return all questions for a given session."""
    questions = (
        db.query(_db.Question)
        .filter(_db.Question.session_id == session_id)
        .all()
    )

    return [
        QuestionOut(
            id=q.id,
            text=q.text,
            option_a=q.option_a,
            option_b=q.option_b,
            option_c=q.option_c,
            option_d=q.option_d,
            difficulty=q.difficulty,
        )
        for q in questions
    ]


@app.post("/submit", response_model=dict)
def submit_answers(req: SubmitReq, db: Session = Depends(get_db)):
    """Store responses for a session. If a response exists, update it."""
    sess = db.query(_db.Session).filter(_db.Session.id == req.session_id).first()
    if sess is None:
        raise HTTPException(status_code=404, detail="session not found")

    from sqlalchemy.exc import IntegrityError

    inserted = 0

    for ans in req.answers:
        q = (
            db.query(_db.Question)
            .filter(
                _db.Question.id == ans.question_id,
                _db.Question.session_id == req.session_id,
            )
            .first()
        )
        if q is None:
            # ignore answers to unknown questions
            continue

        correct_letter = (q.correct or "").strip().upper()
        selected_letter = (ans.selected or "").strip().upper()
        is_corr = 1 if selected_letter == correct_letter else 0

        resp = _db.Response(
            session_id=req.session_id,
            question_id=ans.question_id,
            selected=ans.selected,
            is_correct=is_corr,
        )

        db.add(resp)
        try:
            db.commit()
            inserted += 1
        except IntegrityError:
            # already answered: update the existing row
            db.rollback()
            existing = (
                db.query(_db.Response)
                .filter(
                    _db.Response.session_id == req.session_id,
                    _db.Response.question_id == ans.question_id,
                )
                .first()
            )
            if existing:
                existing.selected = ans.selected
                existing.is_correct = is_corr
                db.commit()
                inserted += 1

    return {"inserted": inserted}


# -----------------------------
# Question generator
# -----------------------------
def generate_questions_inline(db: Session, session_id: int, count: int = 6):
    """Create a bunch of simple arithmetic questions for a session."""
    import random

    for _ in range(count):
        a = random.randint(5, 50)
        b = random.randint(5, 50)
        answer = a + b

        # make three different wrong answers near the true one
        distractors = set()
        while len(distractors) < 3:
            delta = random.randint(-5, 5)
            candidate = answer + delta
            if candidate > 0 and candidate != answer:
                distractors.add(candidate)

        wrong = list(distractors)

        q = _db.Question(
            session_id=session_id,
            text=f"What is {a} + {b}?",
            option_a=str(answer),      # correct
            option_b=str(wrong[0]),
            option_c=str(wrong[1]),
            option_d=str(wrong[2]),
            correct="A",
            difficulty=random.choice(["easy", "medium", "hard"]),
        )
        db.add(q)

    db.commit()
