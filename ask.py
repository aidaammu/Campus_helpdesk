"""CLI entry point for asking a single question to the NFIT Campus Help Desk."""

import argparse
import json
import sys

from helpdesk import ask


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ask the NFIT Campus Help Desk AI a question."
    )
    parser.add_argument(
        "question",
        nargs="*",
        help="Question to ask. Omit to start an interactive session.",
    )
    args = parser.parse_args()

    if args.question:
        question = " ".join(args.question).strip()
        if not question:
            print("Error: Question must not be empty.", file=sys.stderr)
            sys.exit(1)
        result = ask(question)
        print(json.dumps(result, indent=2, ensure_ascii=False))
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
            print(json.dumps(ask(q), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
