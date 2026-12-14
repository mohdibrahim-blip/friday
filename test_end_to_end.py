#!/usr/bin/env python
"""
End-to-end test for FRIDAY voice pipeline.
Tests the complete sequence:
1. Enable VoicePipeline
2. Play startup greeting
3. Detect spoken wake-word "FRIDAY"
4. Record spoken question
5. Transcribe using Moonshine/Piper
6. Send through Friday.ask() / Qwen3 pipeline
7. Speak answer using Piper Jenny model
8. Return to listening state (conversation mode)
"""

import os
import sys
import time
import signal

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    print("=" * 60)
    print("FRIDAY End-to-End Voice Pipeline Test")
    print("=" * 60)
    print()
    print("This test will:")
    print("  1. Enable the voice pipeline")
    print("  2. Play the startup greeting")
    print("  3. Wait for you to say 'FRIDAY'")
    print("  4. Record and process your question")
    print("  5. Speak the answer")
    print("  6. Continue listening (conversation mode)")
    print()
    print("Press Ctrl+C at any time to stop.")
    print()

    from friday.voice.listener import VoicePipeline

    # Create pipeline with greeting on start
    pipeline = VoicePipeline(greeting_on_start=True)

    # Set up state change callback
    def on_state_change(new_state, old_state):
        print(f"\n[State Change] {old_state} -> {new_state}")

    pipeline.on_state_changed = on_state_change

    # Track if we've completed one full wake-word -> response cycle
    cycle_complete = False

    def on_wake_word_detected(name):
        nonlocal cycle_complete
        if cycle_complete:
            print("\n[WAKE WORD] Subsequent wake-word detected in conversation mode!")

    pipeline.on_wake_word_detected = on_wake_word_detected

    print("Starting voice pipeline...")
    print("-" * 40)

    # Run the pipeline - it will handle everything including greeting
    try:
        # Use run() which is a blocking wait loop
        # It enables voice, plays greeting, and waits for Ctrl+C
        pipeline.run(greeting=True)
    except KeyboardInterrupt:
        print("\n\n[User Interrupt] Shutting down...")
        pipeline.disable_voice()
    except Exception as e:
        print(f"\n[Fatal Error] {e}")
        import traceback
        traceback.print_exc()
        return 1

    print("\n" + "=" * 60)
    print("Test completed successfully!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())