import type {
  AnswerResult, AttemptResult, AuthUser, ClassOverview, Diagnosis, EdgeStat, Exercise, Health, LearningPath, MasteryRow,
  Problem, ReviewQueue, Student, TokenResponse,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "";

// set by AuthProvider
let token: string | null = null;
let onUnauthorized: () => void = () => {};

export function setAuth(nextToken: string | null, handler?: () => void) {
  token = nextToken;
  if (handler) onUnauthorized = handler;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init?.headers,
    },
  });
  if (response.status === 401 && token) onUnauthorized();
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // keep statusText
    }
    throw new ApiError(response.status, detail);
  }
  return response.json() as Promise<T>;
}

const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  health: () => request<Health>("/api/health"),
  login: (email: string, password: string) => post<TokenResponse>("/api/auth/login", { email, password }),
  register: (name: string, email: string, password: string) =>
    post<TokenResponse>("/api/auth/register", { name, email, password }),
  me: () => request<AuthUser>("/api/auth/me"),
  students: () => request<Student[]>("/api/students"),
  student: (id: number) => request<Student>(`/api/students/${id}`),
  createStudent: (name: string) => post<Student>("/api/students", { name }),
  problems: () => request<Problem[]>("/api/problems"),
  mastery: (studentId: number) => request<MasteryRow[]>(`/api/students/${studentId}/mastery`),
  submitAttempt: (studentId: number, problemId: string, code: string) =>
    post<AttemptResult>(`/api/students/${studentId}/attempts`, { problem_id: problemId, code }),
  diagnosis: (studentId: number, conceptId: string) =>
    request<Diagnosis>(`/api/students/${studentId}/diagnosis/${conceptId}`),
  learningPath: (studentId: number, conceptId: string) =>
    request<LearningPath>(`/api/students/${studentId}/learning-path/${conceptId}`),
  reviews: (studentId: number) => request<ReviewQueue>(`/api/students/${studentId}/reviews`),
  practice: (studentId: number, conceptId: string, fresh = false) =>
    post<Exercise[]>(`/api/students/${studentId}/practice`, { concept_id: conceptId, fresh }),
  probe: (studentId: number, targetId: string) =>
    post<Exercise[]>(`/api/students/${studentId}/probe`, { target_id: targetId }),
  answer: (studentId: number, exerciseId: number, answer: string) =>
    post<AnswerResult>(`/api/students/${studentId}/exercises/${exerciseId}/answer`, { answer }),
  classOverview: () => request<ClassOverview>("/api/teacher/overview"),
  edges: (minSupport = 2) => request<EdgeStat[]>(`/api/teacher/edges?min_support=${minSupport}`),
};
