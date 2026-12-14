"""CLI: python main.py "câu hỏi của khách" """
import sys

from agent import run_agent


def main():
    query = " ".join(sys.argv[1:]).strip()
    if not query:
        query = input("Câu hỏi của khách: ")
    result = run_agent(query)
    print("--- TRACE ---")
    for line in result.trace:
        print(" ", line)
    print("--- ĐÁP ---")
    print(result.answer)
    if result.handoff:
        print(f"[HANDOFF] {result.stop_reason}")


if __name__ == "__main__":
    main()
