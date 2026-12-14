"""Test Piper TTS with the Hebrew model that's already installed."""
import subprocess
result = subprocess.run(
    ["cmd", "/c", r".venv\Scripts\python.exe", "-c",
     "from piper_tts import PiperVoice; v = PiperVoice(r'.venv\Lib\site-packages\piper_tts\hebrew\nakdimon.onnx'); print('Success, sample rate:', v.sample_rate)"],
    capture_output=True, text=True, cwd=r"C:\Users\mohdi\OneDrive\Desktop\Friday"
)
print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
