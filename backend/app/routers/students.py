from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Problem, Student
from ..schemas import (
    AnswerCreate, AnswerResultOut, AttemptCreate, AttemptResultOut, DiagnosisOut, ExerciseOut,
    LearningPathOut, MasteryOut, PracticeRequest, ProbeRequest, ReviewQueueOut, ScoreChangeOut, StudentCreate,
    StudentOut,
)
from ..services import auth, mastery, tutor
from ..services.llm import LLMProvider
from .deps import get_llm, require_teacher, student_access

router = APIRouter(prefix="/api/students", tags=["students"])
own = [Depends(student_access)]  # teacher, or the student themselves


@router.post("", response_model=StudentOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_teacher)])
def create_student(body: StudentCreate, db: Session = Depends(get_db)):
    student = Student(name=body.name.strip())
    db.add(student)
    if body.email is not None:
        try:
            auth.create_user(db, body.email, body.password, "student", student)
        except auth.EmailTaken:
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.commit()
    return student


@router.get("", response_model=list[StudentOut], dependencies=[Depends(require_teacher)])
def list_students(db: Session = Depends(get_db)):
    return db.scalars(select(Student).order_by(Student.id)).all()


@router.get("/{student_id}", response_model=StudentOut, dependencies=own)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return tutor.get_student(db, student_id)


@router.get("/{student_id}/mastery", response_model=list[MasteryOut], dependencies=own)
def get_mastery(student_id: int, db: Session = Depends(get_db)):
    tutor.get_student(db, student_id)
    scores = mastery.get_scores(db, student_id)
    names = tutor.concept_names(db)
    return [MasteryOut(concept_id=cid, concept_name=names[cid],
                       score=scores[cid].score if cid in scores else None,
                       evidence_count=scores[cid].evidence_count if cid in scores else 0)
            for cid in tutor.load_graph(db).topological_order()]


@router.post("/{student_id}/attempts", response_model=AttemptResultOut, status_code=status.HTTP_201_CREATED,
             dependencies=own)
def submit_attempt(student_id: int, body: AttemptCreate, db: Session = Depends(get_db),
                   llm: LLMProvider = Depends(get_llm)):
    result = tutor.submit_attempt(db, llm, student_id, body.problem_id, body.code)
    problem_concept = db.get(Problem, body.problem_id).concept_id
    return AttemptResultOut(
        attempt_id=result.attempt.id,
        passed=result.attempt.passed,
        findings=[f.to_dict() for f in result.findings],
        score_changes=[ScoreChangeOut(concept_id=c.concept_id, old=c.old, new=c.new) for c in result.changes],
        diagnosis=tutor.diagnosis_report(db, llm, student_id, problem_concept),
    )


@router.get("/{student_id}/diagnosis/{concept_id}", response_model=DiagnosisOut, dependencies=own)
def get_diagnosis(student_id: int, concept_id: str, db: Session = Depends(get_db),
                  llm: LLMProvider = Depends(get_llm)):
    return tutor.diagnosis_report(db, llm, student_id, concept_id)


@router.get("/{student_id}/learning-path/{concept_id}", response_model=LearningPathOut, dependencies=own)
def get_learning_path(student_id: int, concept_id: str, db: Session = Depends(get_db)):
    return tutor.learning_path_report(db, student_id, concept_id)


@router.get("/{student_id}/reviews", response_model=ReviewQueueOut, dependencies=own)
def get_reviews(student_id: int, db: Session = Depends(get_db)):
    return tutor.review_report(db, student_id)


@router.post("/{student_id}/practice", response_model=list[ExerciseOut], dependencies=own)
def practice(student_id: int, body: PracticeRequest, db: Session = Depends(get_db),
             llm: LLMProvider = Depends(get_llm)):
    return tutor.practice_set(db, llm, student_id, body.concept_id, fresh=body.fresh)


@router.post("/{student_id}/probe", response_model=list[ExerciseOut], dependencies=own)
def probe(student_id: int, body: ProbeRequest, db: Session = Depends(get_db)):
    return tutor.probe_set(db, student_id, body.target_id)


@router.post("/{student_id}/exercises/{exercise_id}/answer", response_model=AnswerResultOut,
             dependencies=own)
def answer(student_id: int, exercise_id: int, body: AnswerCreate, db: Session = Depends(get_db)):
    return tutor.answer_exercise(db, student_id, exercise_id, body.answer)
