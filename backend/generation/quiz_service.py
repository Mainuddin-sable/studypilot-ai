
"""
StudyPilot - Quiz Service

Combines quiz generation and answer evaluation.
"""

from backend.generation.quiz_generator import generate_quiz
from backend.generation.quiz_evaluator import evaluate_quiz


def create_quiz(
    user_id: str,
    topic: str,
    num_questions: int = 5
) -> list[dict]:

    return generate_quiz(
        user_id=user_id,
        topic=topic,
        num_questions=num_questions
    )


def submit_quiz(
    questions: list[dict],
    student_answers: dict
) -> dict:

    return evaluate_quiz(
        questions=questions,
        student_answers=student_answers
    )
