"""Test Piper TTS with the Hebrew model that's already installed."""
from piper_tts import PiperVoice

model_path = r'.venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx'
print(f"Loading model from: {model_path}")
v = PiperVoice(model_path)
print(f"Success, sample rate: {v.sample_rate}")
