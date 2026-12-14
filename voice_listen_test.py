#!/usr/bin/env python
"""
Interactive end-to-end test for FRIDAY voice assistant.

This script tests the complete voice pipeline:
1. Plays the startup greeting
2. Listens for wake-word "FRIDAY"
3. Records your question
4. Transcribes using Moonshine
5. Processes through Friday.answer()
6. Speaks response using Piper Jenny

Usage:
    python voice_listen_test.py

Press Ctrl+C to exit at any time.
"""

from friday.voice.listener import VoicePipeline
import signal
import sys

# Global flag for graceful shutdown
_shutdown_requested = False

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    global _shutdown_requested
    _shutdown_requested = True
    print("\n\nShutdown requested...")
    sys.exit(0)

def main():
    """Run the interactive voice pipeline test."""
    global _shutdown_requested

    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)

    print("=" * 60)
    print("FRIDAY Voice Assistant - Interactive Test")
    print("=" * 60)
    print()
    print("This test will:")
    print("  1. Play a startup greeting")
    print("  2. Listen for the wake-word 'FRIDAY'")
    print("  3. Record and transcribe your question")
    print("  4. Generate and speak the response")
    print("  5. Return to listening state")
    print()
    print("Say 'FRIDAY' when ready, or Ctrl+C to exit.")
    print()

    # Create pipeline with greeting on start
    # The pipeline will:
    # 1. Play greeting FIRST (blocking)
    # 2. Enable microphone and wake-word detection
    # 3. Enter listening mode
    pipeline = VoicePipeline(greeting_on_start=True)

    # Enable voice and run the pipeline loop
    # This blocks until Ctrl+C is pressed
    pipeline.run(greeting=True)

    print("\nFRIDAY stopped.")

if __name__ == "__main__":
    main()