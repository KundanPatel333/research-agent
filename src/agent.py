"""
agent.py
--------
CLI entry point for the Research Agent (with Citations).

Usage:
    python src/agent.py ingest --docs data/sample_docs
    python src/agent.py ask "What is the maternity leave duration?"
    python src/agent.py chat
"""

import argparse
import sys
from ingest import build_index
from query import ask, format_citation_key


def cmd_ingest(args):
    print(f"Ingesting PDFs from: {args.docs}")
    build_index(args.docs)


def cmd_ask(args):
    answer, sources = ask(args.question, k=args.k)
    print("\nAnswer:\n" + answer)
    if sources:
        print(format_citation_key(sources))


def cmd_chat(args):
    print("Research Agent — interactive mode. Type 'exit' to quit.\n")
    while True:
        try:
            question = input("Question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue
        answer, sources = ask(question, k=args.k)
        print("\nAnswer:\n" + answer)
        if sources:
            print(format_citation_key(sources))
        print()


def main():
    parser = argparse.ArgumentParser(description="Research Agent (with Citations)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Build the FAISS index from a folder of PDFs")
    p_ingest.add_argument("--docs", required=True, help="Folder containing source PDFs")
    p_ingest.set_defaults(func=cmd_ingest)

    p_ask = sub.add_parser("ask", help="Ask a single question")
    p_ask.add_argument("question", help="The question to ask")
    p_ask.add_argument("--k", type=int, default=4, help="Number of chunks to retrieve")
    p_ask.set_defaults(func=cmd_ask)

    p_chat = sub.add_parser("chat", help="Interactive question loop")
    p_chat.add_argument("--k", type=int, default=4, help="Number of chunks to retrieve")
    p_chat.set_defaults(func=cmd_chat)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    sys.exit(main())
