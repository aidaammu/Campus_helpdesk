"""CLI entry point for asking a single question to the NFIT Campus Help Desk."""

import argparse
import json
import sys

from helpdesk import ask


def format_result(result: dict, as_json: bool = False) -> str:
    if as_json:
        return json.dumps(result, indent=2, ensure_ascii=False)

    answer = str(result.get("answer", "")).strip()
    if result.get("dont_know"):
        return f"{answer}\ndont_know: true" if answer else "dont_know: true"

    lines = [answer]
    sources = result.get("sources") or []
    if sources:
        source_text = ", ".join(f"{s['doc']} (page {s['page']})" for s in sources)
        lines.append(f"Sources: {source_text}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ask the NFIT Campus Help Desk AI a question."
    )
    parser.add_argument(
        "question",
        nargs="*",
        help="Question to ask. Omit to start an interactive session.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full raw JSON response including dont_know.",
    )
    args = parser.parse_args()

    if args.question:
        question = " ".join(args.question).strip()
        if not question:
            print("Error: Question must not be empty.", file=sys.stderr)
            sys.exit(1)
        result = ask(question)
        print(format_result(result, as_json=args.json))
        return

    print("NFIT Campus Help Desk CLI (type 'exit' or 'quit' to stop)")
    while True:
        try:
            q = input("\nAsk a question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if q.lower() in {"exit", "quit"}:
            break
        if q:
            print(format_result(ask(q), as_json=args.json))


if __name__ == "__main__":
    main()
