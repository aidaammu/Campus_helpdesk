"""Batch runner to evaluate NFIT Campus Help Desk on a questions JSON file."""

import json
import sys
from pathlib import Path

from helpdesk import ask


def main() -> None:
    if len(sys.argv) == 1:
        questions_path = Path("sample_questions.json")
        results_path = Path("results.json")
    elif len(sys.argv) == 3:
        questions_path = Path(sys.argv[1])
        results_path = Path(sys.argv[2])
    else:
        print("Usage: python run_questions.py [<questions.json> <results.json>]")
        sys.exit(1)

    with questions_path.open("r", encoding="utf-8") as f:
        questions = json.load(f)

    results = []
    for item in questions:
        qid = item["id"]
        question_text = item["question"]
        res = ask(question_text)
        results.append(
            {
                "id": qid,
                "question": question_text,
                "answer": res["answer"],
                "sources": res["sources"],
                "dont_know": res["dont_know"],
            }
        )
        print(f"[{qid}] dont_know={res['dont_know']} | sources={res['sources']}")

    with results_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(results)} results to {results_path}")


if __name__ == "__main__":
    main()
