# Test Piper TTS
import sys
sys.path.insert(0, r'.venv\Lib\site-packages')

from piper_tts import PiperVoice
from piper_tts.config import PiperConfig

model_path = r'.venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx'

# Try loading with config
try:
    config = PiperConfig.from_file(model_path)
    print("Loaded config successfully")
    voice = PiperVoice(model_path, config)
    print(f"Success, sample rate: {voice.sample_rate}")
except Exception as e:
    print(f"Config approach failed: {e}")

# Try from_onnx if available
try:
    voice = PiperVoice.from_onnx(model_path)
    print(f"from_onnx Success, sample rate: {voice.sample_rate}")
except Exception as e:
    print(f"from_onnx failed: {e}")
