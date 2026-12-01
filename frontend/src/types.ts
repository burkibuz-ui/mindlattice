// same shapes as backend/app/schemas.py

export interface AuthUser {
  id: number;
  email: string;
  role: "student" | "teacher";
  student_id: number | null;
  name: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface Health {
  status: string;
  llm_provider: string;
  demo: boolean;
  registration: boolean;
}

export interface Student {
  id: number;
  name: string;
  created_at: string;
}

export interface Problem {
  id: string;
  title: string;
  prompt: string;
  concept_id: string;
  starter_code: string;
  expected_output: string;
}

export interface ConceptNode {
  id: string;
  name: string;
  score: number | null;
  evidence_count: number;
}

export interface Finding {
  rule: string;
  concept_id: string;
  line: number | null;
  message: string;
  hint: string;
}

export interface Diagnosis {
  target: ConceptNode;
  root_cause: ConceptNode;
  chain: ConceptNode[];
  confidence: number;
  confidence_label: "low" | "medium" | "high";
  weak_concepts: ConceptNode[];
  probe_concepts: ConceptNode[];
  explanation: string;
  evidence: Finding | null;
}

export interface ScoreChange {
  concept_id: string;
  old: number;
  new: number;
}

export interface AttemptResult {
  attempt_id: number;
  passed: boolean;
  findings: Finding[];
  score_changes: ScoreChange[];
  diagnosis: Diagnosis;
}

export interface Exercise {
  id: number;
  concept_id: string;
  kind: "predict_output" | "spot_bug" | "concept_check";
  question: string;
  code: string;
  options: string[];
}

export interface AnswerResult {
  correct: boolean;
  correct_answer: string;
  explanation: string;
  concept_id: string;
  old_score: number;
  new_score: number;
}

export interface MasteryRow {
  concept_id: string;
  concept_name: string;
  score: number | null;
  evidence_count: number;
}

export type StudentStatus = "on_track" | "practicing" | "needs_help" | "no_data";

export interface StudentRow {
  student_id: number;
  name: string;
  topic: { id: string; name: string } | null;
  root_cause: { id: string; name: string } | null;
  status: StudentStatus;
}

export interface ClassOverview {
  students: StudentRow[];
  root_causes: { id: string; name: string; count: number }[];
}

export type PathStatus = "weak" | "untested" | "practicing" | "mastered";

export interface PathStep {
  concept_id: string;
  name: string;
  status: PathStatus;
  score: number | null;
  exercises_needed: number;
  is_root_cause: boolean;
  is_target: boolean;
}

export interface LearningPath {
  target: { id: string; name: string };
  root_cause: { id: string; name: string };
  total_exercises: number;
  steps: PathStep[];
}

export interface ReviewItem {
  concept_id: string;
  name: string;
  score: number;
  recall: number;
  due_at: string;
  is_due: boolean;
}

export interface ReviewQueue {
  due_count: number;
  items: ReviewItem[];
}

export interface EdgeStat {
  prerequisite: { id: string; name: string };
  concept: { id: string; name: string };
  strength: number;
  support: number;
  both_weak: number;
}
