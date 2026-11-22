
"""
StudyPilot - Quiz Evaluator

Evaluates student answers and calculates quiz scores.
"""


def evaluate_quiz(
    questions: list[dict],
    student_answers: dict
) -> dict:

    if not questions:
        raise ValueError("Questions cannot be empty.")

    if not isinstance(student_answers, dict):
        raise ValueError("Student answers must be a dictionary.")

    results = []
    score = 0

    for index, question in enumerate(questions):

        selected = student_answers.get(str(index))
        correct = question["correct_answer"]

        is_correct = selected == correct

        if is_correct:
            score += 1

        results.append({
            "question": question["question"],
            "selected_answer": selected,
            "correct_answer": correct,
            "is_correct": is_correct,
            "explanation": question["explanation"]
        })

    total = len(questions)
    percentage = round((score / total) * 100, 2)

    return {
        "score": score,
        "total_questions": total,
        "percentage": percentage,
        "results": results
    }
