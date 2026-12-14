#!/usr/bin/env python
"""
run_voice_session.py

Interactive voice session runner for FRIDAY.

This script starts the complete voice pipeline and keeps the process
alive until the user presses Ctrl+C or says "go to sleep" / "goodbye".

Usage:
    python run_voice_session.py
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import signal
import time
from friday.voice.listener import VoicePipeline


def main():
    """Main entry point for voice session."""
    print("=" * 60)
    print("FRIDAY Voice Assistant - Interactive Session")
    print("=" * 60)
    print()
    print("Commands:")
    print("  'FRIDAY'          - Activate wake-word")
    print("  'go to sleep'     - Return to wake-word mode")
    print("  'goodbye' / 'exit' - Exit the session")
    print("  Ctrl+C            - Emergency exit")
    print()

    # Create and run pipeline
    pipeline = VoicePipeline(
        wake_word_threshold=0.60,
        vad_silence_threshold=0.01,
        vad_silence_duration=1.2,
        vad_max_duration=15.0,
        tts_speaking_rate=1.0,
        greeting_on_start=True,
    )

    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        print("\n\nShutdown signal received...")
        pipeline.disable_voice()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Run the pipeline (blocking)
    try:
        pipeline.run(greeting=True)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        pipeline.disable_voice()
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        pipeline.disable_voice()
        sys.exit(1)


if __name__ == "__main__":
    main()