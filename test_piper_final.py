#!/usr/bin/env python3
"""Final test for Piper TTS with the Hebrew model that's already installed."""
import sys
import os

# Add piper_tts to path
sys.path.insert(0, r".venv\Lib\site-packages")

from piper_tts import PiperVoice

model_path = r".venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx"

print(f"Loading model from: {model_path}")
try:
    v = PiperVoice(model_path)
    print(f"Success! Sample rate: {v.sample_rate}")

    # Test synthesis
    text = "Hello, this is a test of the Piper TTS system."
    print(f"Synthesizing: {text}")
    result = v.synthesis(text)
    print(f"Synthesis successful, {len(result)} bytes")

    # Convert to numpy and play
    import numpy as np
    import sounddevice as sd
    audio = np.frombuffer(result, dtype=np.int16)
    print(f"Playing audio at {v.sample_rate} Hz...")
    sd.play(audio, samplerate=v.sample_rate)
    sd.wait()
    print("Playback complete!")
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
