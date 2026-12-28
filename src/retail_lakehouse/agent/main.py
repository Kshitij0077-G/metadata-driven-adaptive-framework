from .graph import ask_agent


def main():
    print("Retail Lakehouse AI Agent")
    print("Ask SQL or ETL question. Type exit to stop.")
    print()

    while True:
        question = input("Question: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("Bye")
            break

        if not question:
            continue

        result = ask_agent(question)

        print()
        print(f"Route: {result['route']}")
        print(result["answer"])
        print()


if __name__ == "__main__":
    main()
