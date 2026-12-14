from piper import PiperVoice
import sounddevice as sd
import numpy as np

# Use the Hebrew model that's already installed in piper_tts package
model_path = r".venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx"

print(f"Loading model from: {model_path}")
voice = PiperVoice(model_path)
print(f"Model loaded! Sample rate: {voice.sample_rate}")

# Test synthesis
text = "Hello, this is a test of the Piper TTS system."
print(f"Synthesizing: {text}")
result = voice.synthesis(text)
print(f"Synthesis successful, {len(result)} bytes")

# Convert to numpy and play
audio = np.frombuffer(result, dtype=np.int16)
print(f"Audio array length: {len(audio)}")
print(f"Playing audio at {voice.sample_rate} Hz...")

sd.play(audio, samplerate=voice.sample_rate)
sd.wait()
print("Playback complete!")
