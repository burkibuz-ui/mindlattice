import json

import httpx

from app.services.llm import ClaudeLLM, MockLLM, clean_exercise

WRONG_SUM = "total = 0\nfor n in range(1, 6):\n    total = n\nprint(total)\n"
GOOD = {"kind": "predict_output", "question": "What is printed?", "code": "x = 1\nx = x + 2\nprint(x)",
        "options": ["1", "3", "2"], "answer": "3", "explanation": "x starts at 1 and 2 is added."}


def test_clean_exercise_keeps_valid_items_only():
    assert clean_exercise(GOOD)["answer"] == "3"
    assert clean_exercise({**GOOD, "answer": "4"}) is None  # answer not an option
    assert clean_exercise({**GOOD, "kind": "essay"}) is None
    assert clean_exercise({**GOOD, "options": ["3", "3"]}) is None
    assert clean_exercise({**GOOD, "options": ["3"]}) is None
    assert clean_exercise("not a dict") is None
    assert clean_exercise({k: v for k, v in GOOD.items() if k != "explanation"}) is None


def test_claude_generates_exercises_and_drops_bad_ones():
    reply = "Here you go:\n" + json.dumps([GOOD, {**GOOD, "answer": "nope"}])
    client = httpx.Client(transport=httpx.MockTransport(
        lambda _: httpx.Response(200, json={"content": [{"type": "text", "text": reply}]})))
    llm = ClaudeLLM(api_key="k", client=client)
    assert llm.generate_exercises("Updating a variable", "x = x + 1", [], 3) == [GOOD]


def test_claude_generation_failure_returns_nothing():
    client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(500)))
    assert ClaudeLLM(api_key="k", client=client).generate_exercises("A", "B", [], 3) == []
    garbage = httpx.Client(transport=httpx.MockTransport(
        lambda _: httpx.Response(200, json={"content": [{"type": "text", "text": "no json here"}]})))
    assert ClaudeLLM(api_key="k", client=garbage).generate_exercises("A", "B", [], 3) == []


def test_mock_does_not_generate():
    assert MockLLM().generate_exercises("A", "B", [], 3) == []


def test_fresh_practice_offline_reshuffles_the_bank(client, student_id):
    fresh = client.post(f"/api/students/{student_id}/practice",
                        json={"concept_id": "variable-update", "fresh": True}).json()
    assert len(fresh) == 3
    assert all(e["concept_id"] == "variable-update" and "answer" not in e for e in fresh)


def test_generated_exercises_are_stored_and_answerable(client, student_id):
    class Generating(MockLLM):
        def generate_exercises(self, concept_name, concept_description, examples, count):
            assert examples, "the bank is sent as examples"
            return [GOOD]

    client.app.state.llm = Generating()
    fresh = client.post(f"/api/students/{student_id}/practice",
                        json={"concept_id": "variable-update", "fresh": True}).json()
    assert [e["question"] for e in fresh] == ["What is printed?"]
    result = client.post(f"/api/students/{student_id}/exercises/{fresh[0]['id']}/answer",
                         json={"answer": "3"}).json()
    assert result["correct"] is True


def test_probe_asks_about_untested_prerequisites(client, student_id):
    client.post(f"/api/students/{student_id}/attempts", json={"problem_id": "sum-1-to-5", "code": WRONG_SUM})
    diagnosis = client.get(f"/api/students/{student_id}/diagnosis/for-loops").json()
    probes = {c["id"] for c in diagnosis["probe_concepts"]}
    assert probes

    questions = client.post(f"/api/students/{student_id}/probe", json={"target_id": "for-loops"}).json()
    assert {q["concept_id"] for q in questions} == probes
    assert all("answer" not in q for q in questions)


def test_probe_unknown_concept(client, student_id):
    assert client.post(f"/api/students/{student_id}/probe", json={"target_id": "nope"}).status_code == 404
