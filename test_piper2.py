#!/usr/bin/env python3
from piper import PiperVoice
import os

# Try loading the Hebrew model that came installed
hebrew_model = r".venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx"
english_model = r"en_US-lessac.onnx"

# Try Hebrew model first
if os.path.exists(hebrew_model):
    print(f"Trying Hebrew model: {hebrew_model}")
    try:
        voice = PiperVoice(hebrew_model)
        print(f"Hebrew model loaded! Sample rate: {voice.sample_rate}")

        # Test synthesis
        result = voice.synthesis("Hello, this is a test of the Piper TTS system.")
        print(f"Synthesis successful, {len(result)} bytes")

        # Try playing
        import sounddevice as sd
        import numpy as np
        audio = np.frombuffer(result, dtype=np.int16)
        sd.play(audio, samplerate=voice.sample_rate)
        sd.wait()
        print("Playback complete!")
    except Exception as e:
        print(f"Hebrew model error: {type(e).__name__}: {e}")
else:
    print(f"Hebrew model not found at: {hebrew_model}")

# Try English model
if os.path.exists(english_model):
    print(f"\nTrying English model: {english_model}")
    try:
        voice = PiperVoice(english_model)
        print(f"English model loaded! Sample rate: {voice.sample_rate}")
    except Exception as e:
        print(f"English model error: {type(e).__name__}: {e}")
else:
    print(f"\nEnglish model not found at: {english_model}")
