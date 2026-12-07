import json
import sys
from helpdesk import ask


def main():
    if len(sys.argv) != 3:
        print("Usage: python run_questions.py <questions.json> <results.json>")
        sys.exit(1)

    questions_path = sys.argv[1]
    results_path = sys.argv[2]

    with open(questions_path, "r", encoding="utf-8") as f:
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

    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(results)} results to {results_path}")


if __name__ == "__main__":
    main()