"""Tests for Conversation memory management."""

import sys
sys.path.insert(0, "C:/Users/mohdi/OneDrive/Desktop/Friday")

from friday.memory.conversation import Conversation
from friday.config.config import MAX_HISTORY


def test_conversation_add_user():
    """Test adding user messages."""
    conv = Conversation()
    conv.add_user("Hello")
    conv.add_user("World")

    messages = conv.get_messages()
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["content"] == "World"


def test_conversation_add_assistant():
    """Test adding assistant messages."""
    conv = Conversation()
    conv.add_assistant("Hi there")

    messages = conv.get_messages()
    assert len(messages) == 1
    assert messages[0]["role"] == "assistant"
    assert messages[0]["content"] == "Hi there"


def test_conversation_max_history_enforcement():
    """Test that MAX_HISTORY is enforced."""
    conv = Conversation()

    # Add more messages than MAX_HISTORY
    for i in range(MAX_HISTORY + 5):
        conv.add_user(f"Message {i}")

    messages = conv.get_messages()
    assert len(messages) == MAX_HISTORY
    # Should keep the last MAX_HISTORY messages
    assert messages[0]["content"] == f"Message {5}"
    assert messages[-1]["content"] == f"Message {MAX_HISTORY + 4}"


def test_conversation_mixed_history():
    """Test mixed user/assistant history with trimming."""
    conv = Conversation()

    for i in range(MAX_HISTORY + 2):
        conv.add_user(f"User {i}")
        conv.add_assistant(f"Assistant {i}")

    messages = conv.get_messages()
    assert len(messages) == MAX_HISTORY
    # Should have alternating user/assistant from the end


if __name__ == "__main__":
    test_conversation_add_user()
    test_conversation_add_assistant()
    test_conversation_max_history_enforcement()
    test_conversation_mixed_history()
    print("All conversation tests passed!")