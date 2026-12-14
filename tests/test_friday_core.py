"""Tests for Friday core functionality."""

import sys
sys.path.insert(0, "C:/Users/mohdi/OneDrive/Desktop/Friday")

from friday.core.friday import Friday
from friday.memory.manager import MemoryManager


def test_friday_ask_returns_string():
    """Test that Friday.ask() returns a string (not None)."""
    friday = Friday()

    # Test time_local route (deterministic, no LLM needed)
    response = friday.ask("What time is it?")
    assert isinstance(response, str), f"Expected string, got {type(response)}"
    assert "Sir" in response
    assert "time" in response.lower()


def test_friday_ask_date_returns_string():
    """Test date route returns string."""
    friday = Friday()

    response = friday.ask("What is today's date?")
    assert isinstance(response, str), f"Expected string, got {type(response)}"
    assert "Sir" in response
    assert "date" in response.lower()


def test_friday_conversation_history_updated():
    """Test that both user and assistant messages are recorded."""
    friday = Friday()

    # Clear any existing history
    friday.memory.messages.clear()

    response = friday.ask("What time is it?")

    messages = friday.memory.get_messages()
    assert len(messages) == 2, f"Expected 2 messages (user + assistant), got {len(messages)}"
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "What time is it?"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == response


def test_memory_manager_shared_instance():
    """Test that Friday and Brain share the same MemoryManager instance."""
    friday = Friday()

    # Both should reference the same object
    assert friday.brain.memory_manager is friday.memory_manager
    assert friday.brain.memory_manager is not None


def test_facts_persistence():
    """Test that facts can be remembered and recalled."""
    friday = Friday()

    # Remember a fact
    friday.remember("test_key", "test_value")

    # Recall it
    value = friday.recall("test_key")
    assert value == "test_value"


if __name__ == "__main__":
    test_friday_ask_returns_string()
    test_friday_ask_date_returns_string()
    test_friday_conversation_history_updated()
    test_memory_manager_shared_instance()
    test_facts_persistence()
    print("All Friday core tests passed!")