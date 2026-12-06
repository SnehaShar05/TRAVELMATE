
from app.rag.llm import generate_completion


def main():

    print("\n" + "=" * 55)
    print("TRAVELMATE COFORGE LLM CONNECTION TEST")
    print("=" * 55)

    prompt = """
Reply with exactly this sentence:

TRAVELMATE LLM CONNECTION SUCCESSFUL
"""

    try:

        answer = generate_completion(
            prompt=prompt,
            temperature=0.3,
            top_p=0.9,
            max_tokens=200
        )

        print("\nLLM RESPONSE:")
        print(answer)

        print("\nLLM connection test passed.")

    except Exception as error:

        print("\nLLM CONNECTION TEST FAILED")
        print("Error:", error)


if __name__ == "__main__":
    main()
