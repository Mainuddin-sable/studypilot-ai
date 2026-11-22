
"""
StudyPilot - Quiz Generator

Generates multiple-choice quizzes from a student's
uploaded study materials using Gemini.
"""

import json
import re

from backend.retrieval.retriever import retrieve_relevant_chunks
from backend.retrieval.context_builder import build_context
from backend.generation.gemini_provider import generate_text


def generate_quiz(
    user_id: str,
    topic: str,
    num_questions: int = 5
) -> list[dict]:

    if not user_id or not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not topic or not topic.strip():
        raise ValueError("Topic cannot be empty.")

    if not 1 <= num_questions <= 10:
        raise ValueError("Number of questions must be between 1 and 10.")

    # Step 1: Retrieve study material
    chunks = retrieve_relevant_chunks(
        user_id=user_id,
        query=topic,
        n_results=5
    )

    if not chunks:
        raise ValueError("No relevant study material found.")

    # Step 2: Build context
    context = build_context(chunks)

    if not context:
        raise ValueError("No usable study context found.")

    # Step 3: Ask Gemini to generate quiz questions
    prompt = f"""
You are StudyPilot, an educational quiz generator.

Generate exactly {num_questions} multiple-choice questions
about: {topic}

Use ONLY the study material below.

Rules:
- Each question must have four options.
- Exactly one option must be correct.
- Avoid duplicate questions.
- Include a short explanation for each answer.
- Do not invent information outside the context.
- Keep the difficulty suitable for a college student.

Return ONLY valid JSON in this exact structure:

{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
      }},
      "correct_answer": "A",
      "explanation": "Explanation supported by the study material."
    }}
  ]
}}

STUDY MATERIAL:
{context}
"""

    # Step 4: Generate quiz
    response = generate_text(prompt)

    if not response or not response.strip():
        raise ValueError("Gemini returned an empty response.")

    # Step 5: Parse JSON
    cleaned = response.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError("Gemini returned invalid quiz JSON.") from exc

    questions = data.get("questions")

    if not isinstance(questions, list) or len(questions) != num_questions:
        raise ValueError("Gemini did not return the requested number of questions.")

    # Step 6: Validate question structure
    for question in questions:
        if not isinstance(question, dict):
            raise ValueError("Invalid question format.")

        if not isinstance(question.get("question"), str) or not question["question"].strip():
            raise ValueError("Question text is missing.")

        options = question.get("options")

        if not isinstance(options, dict) or set(options.keys()) != {"A", "B", "C", "D"}:
            raise ValueError("Each question must have four options: A, B, C and D.")

        if not all(isinstance(value, str) and value.strip() for value in options.values()):
            raise ValueError("Quiz options cannot be empty.")

        if question.get("correct_answer") not in {"A", "B", "C", "D"}:
            raise ValueError("Invalid correct answer.")

        if not isinstance(question.get("explanation"), str) or not question["explanation"].strip():
            raise ValueError("Answer explanation is missing.")

    return questions
