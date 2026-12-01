from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ConceptOut(ORM):
    id: str
    name: str
    description: str
    prerequisites: list[str] = []


class GraphOut(BaseModel):
    nodes: list[ConceptOut]
    edges: list[dict[str, str]]  # {"from": prerequisite, "to": concept}


class ProblemOut(ORM):
    id: str
    title: str
    prompt: str
    concept_id: str
    starter_code: str
    expected_output: str


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class StudentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    # optional: give the student a login right away
    email: str | None = Field(default=None, max_length=254, pattern=EMAIL_PATTERN)
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @model_validator(mode="after")
    def login_fields_together(self):
        if (self.email is None) != (self.password is None):
            raise ValueError("email and password must be given together")
        return self


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254, pattern=EMAIL_PATTERN)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    student_id: int | None
    name: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class StudentOut(ORM):
    id: int
    name: str
    created_at: datetime


class MasteryOut(BaseModel):
    concept_id: str
    concept_name: str
    score: float | None
    evidence_count: int


class AttemptCreate(BaseModel):
    problem_id: str
    code: str = Field(max_length=20_000)


class FindingOut(BaseModel):
    rule: str
    concept_id: str
    line: int | None
    message: str
    hint: str


class ScoreChangeOut(BaseModel):
    concept_id: str
    old: float
    new: float


class ConceptNode(BaseModel):
    id: str
    name: str
    score: float | None
    evidence_count: int


class DiagnosisOut(BaseModel):
    target: ConceptNode
    root_cause: ConceptNode
    chain: list[ConceptNode]
    confidence: float
    confidence_label: str
    weak_concepts: list[ConceptNode]
    probe_concepts: list[ConceptNode]
    explanation: str
    evidence: FindingOut | None


class AttemptResultOut(BaseModel):
    attempt_id: int
    passed: bool
    findings: list[FindingOut]
    score_changes: list[ScoreChangeOut]
    diagnosis: DiagnosisOut


class PathStepOut(BaseModel):
    concept_id: str
    name: str
    status: str  # weak | untested | practicing | mastered
    score: float | None
    exercises_needed: int
    is_root_cause: bool
    is_target: bool


class LearningPathOut(BaseModel):
    target: "NamedRef"
    root_cause: "NamedRef"
    total_exercises: int
    steps: list[PathStepOut]


class ReviewItemOut(BaseModel):
    concept_id: str
    name: str
    score: float
    recall: float  # estimated chance the student still remembers it, 0..1
    due_at: datetime
    is_due: bool


class ReviewQueueOut(BaseModel):
    due_count: int
    items: list[ReviewItemOut]


class ExerciseOut(ORM):
    # sent to the student: no answer, no explanation

    id: int
    concept_id: str
    kind: str
    question: str
    code: str
    options: list[str]


class PracticeRequest(BaseModel):
    concept_id: str
    fresh: bool = False  # ask for new exercises instead of the usual set


class ProbeRequest(BaseModel):
    target_id: str


class AnswerCreate(BaseModel):
    answer: str = Field(max_length=200)


class AnswerResultOut(BaseModel):
    correct: bool
    correct_answer: str
    explanation: str
    concept_id: str
    old_score: float
    new_score: float


class NamedRef(BaseModel):
    id: str
    name: str


class StudentRow(BaseModel):
    student_id: int
    name: str
    topic: NamedRef | None
    root_cause: NamedRef | None
    status: str  # on_track | practicing | needs_help | no_data


class RootCauseCount(BaseModel):
    id: str
    name: str
    count: int


class EdgeStatOut(BaseModel):
    prerequisite: NamedRef
    concept: NamedRef
    strength: float  # estimated chance a student weak in `concept` is also weak in `prerequisite`
    support: int
    both_weak: int


class ClassOverviewOut(BaseModel):
    students: list[StudentRow]
    root_causes: list[RootCauseCount]


LearningPathOut.model_rebuild()
