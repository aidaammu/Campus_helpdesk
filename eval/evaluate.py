import json
import sys
import time
from datetime import datetime
from pathlib import Path

# Allow importing helpdesk.py and score.py from project root
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from helpdesk import ask
from score import score


def run_evaluation(questions_file: Path, output_md: Path) -> None:
    with open(questions_file, "r", encoding="utf-8") as f:
        questions = json.load(f)

    results = []
    print(f"Running evaluation on {questions_file.name} ({len(questions)} questions)...")
    for q in questions:
        res = ask(q["question"])
        results.append(
            {
                "id": q["id"],
                "question": q["question"],
                "answer": res["answer"],
                "sources": res["sources"],
                "dont_know": res["dont_know"],
            }
        )
        print(f"  [{q['id']}] dont_know={res['dont_know']} | sources={res['sources']}")
        time.sleep(1.0)  # Gentle pause to respect free-tier API rate limits

    rows, points = score(questions, results)

    # Save raw JSON results alongside the markdown report
    out_json = output_md.with_suffix(".json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Write Markdown report
    lines = [
        f"# Evaluation Report — `{questions_file.name}`",
        "",
        f"*Generated on:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Score Summary",
        "",
        "| Metric | Score |",
        "| :--- | :--- |",
    ]
    for name, value in points.items():
        lines.append(f"| **{name}** | {value:.1f} |")

    lines.extend(
        [
            "",
            "## Per-Question Breakdown",
            "",
            "| ID | Kind | Correct | Source OK | Declined OK |",
            "| :--- | :--- | :---: | :---: | :---: |",
        ]
    )
    for r in rows:
        lines.append(
            f"| {r['id']} | {r['kind']} | {r['correct']} | {r['source']} | {r['declined']} |"
        )

    output_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved report to {output_md}")
    print(f"Total Score: {points['total (50)']:.1f} / 50.0")


if __name__ == "__main__":
    default_q = Path(__file__).resolve().parent / "test_set.json"
    q_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_q
    if not q_path.is_absolute():
        q_path = ROOT_DIR / q_path
    out_path = ROOT_DIR / "eval" / (sys.argv[2] if len(sys.argv) > 2 else "eval_report.md")
    run_evaluation(q_path, out_path)