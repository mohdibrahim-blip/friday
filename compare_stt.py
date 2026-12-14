import time, wave, numpy as np, sounddevice as sd
from moonshine_voice import ModelArch
from friday.voice.transcriber import SafeTranscriber

print("Speak in 2 seconds: 'search for weather in France'")
time.sleep(2)
a = sd.rec(5*16000, samplerate=16000, channels=1, dtype="int16"); sd.wait()
with wave.open("compare.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(a.tobytes())
print("peak amplitude:", round(float(np.abs(a).max())/32768, 3))
for arch in ModelArch:
    try:
        t = SafeTranscriber(model_arch=arch)
        if t.is_available():
            s = time.time(); print(arch.name, "->", repr(t.transcribe("compare.wav")), f"({time.time()-s:.2f}s)")
    except Exception as e:
        print(arch.name, "failed:", e)
