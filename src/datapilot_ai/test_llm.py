from datapilot_ai.llm import get_llm


def test_llm():
    llm = get_llm()

    response = llm.invoke(
        "You are DataPilot AI. Introduce yourself in one sentence."
    )

    print("\nDataPilot AI Response:")
    print(response.content)


if __name__ == "__main__":
    test_llm()