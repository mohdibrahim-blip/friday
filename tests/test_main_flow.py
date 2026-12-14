"""End-to-end test of main.py flow without interactive input."""

import sys
sys.path.insert(0, "C:/Users/mohdi/OneDrive/Desktop/Friday")

from friday.core.friday import Friday


def test_main_flow():
    """Test the main loop flow programmatically."""
    friday = Friday()

    # Test cases: (input, expected keywords in response)
    test_cases = [
        ("What time is it?", ["sir", "time"]),
        ("What is today's date?", ["sir", "date"]),
        ("Hello FRIDAY", ["sir"]),  # Should trigger brain fallback
    ]

    for prompt, expected_keywords in test_cases:
        response = friday.ask(prompt)
        # Safe print for Windows console
        safe_response = response.encode('ascii', 'replace').decode('ascii')
        print(f"User: {prompt}")
        print(f"FRIDAY: {safe_response}")
        print(f"History length: {len(friday.memory.get_messages())}")
        print("-" * 40)

        # Verify response is a string
        assert isinstance(response, str), f"Response should be string, got {type(response)}"

        # Verify expected keywords (case-insensitive)
        response_lower = response.lower()
        for keyword in expected_keywords:
            assert keyword.lower() in response_lower, f"Expected '{keyword}' in response: {response}"

        # Verify conversation history updated
        messages = friday.memory.get_messages()
        assert len(messages) >= 2, "Should have user + assistant messages"
        assert messages[-2]["role"] == "user"
        assert messages[-2]["content"] == prompt
        assert messages[-1]["role"] == "assistant"
        assert messages[-1]["content"] == response

    # Test MAX_HISTORY enforcement with many messages
    print("\nTesting MAX_HISTORY enforcement...")
    friday.memory.messages.clear()
    for i in range(25):
        friday.ask(f"Test message {i}")

    messages = friday.memory.get_messages()
    assert len(messages) == 20, f"MAX_HISTORY=20, but got {len(messages)} messages"
    print(f"MAX_HISTORY enforced: {len(messages)} messages retained")

    print("\n✅ All main flow tests passed!")


if __name__ == "__main__":
    test_main_flow()