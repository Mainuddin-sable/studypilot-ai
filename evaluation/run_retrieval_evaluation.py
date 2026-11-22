
"""
StudyPilot - Retrieval Evaluation

Checks whether retrieved PDF pages match
the expected pages in retrieval_questions.json.
"""

import json
from pathlib import Path

from backend.retrieval.retriever import retrieve_relevant_chunks


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = BASE_DIR / "evaluation" / "retrieval_questions.json"

USER_ID = "student_001"
TOP_K = 5


def evaluate_retrieval():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    total_questions = len(questions)
    successful = 0

    print("\n===== STUDYPILOT RETRIEVAL EVALUATION =====")

    for index, item in enumerate(questions, start=1):
        question = item["question"]
        expected_pages = item["expected_pages"]

        results = retrieve_relevant_chunks(
            user_id=USER_ID,
            query=question,
            n_results=TOP_K
        )

        retrieved_pages = [
            chunk["page_number"] for chunk in results
        ]

        hit = any(
            page in expected_pages
            for page in retrieved_pages
        )

        if hit:
            successful += 1

        print(f"\nQuestion {index}: {question}")
        print(f"Expected pages: {expected_pages}")
        print(f"Retrieved pages: {retrieved_pages}")
        print(f"Result: {'PASS' if hit else 'FAIL'}")

    accuracy = (
        successful / total_questions * 100
        if total_questions else 0
    )

    print("\n===== FINAL RESULTS =====")
    print(f"Successful questions: {successful}/{total_questions}")
    print(f"Page-hit rate: {accuracy:.2f}%")


if __name__ == "__main__":
    evaluate_retrieval()
