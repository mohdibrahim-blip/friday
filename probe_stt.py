import time, wave, json, urllib.request
import numpy as np, sounddevice as sd

print("Speak your question in 2 seconds, recording 5 s...")
time.sleep(2)
a = sd.rec(5*16000, samplerate=16000, channels=1, dtype="int16"); sd.wait()
with wave.open("probe.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(a.tobytes())
print("peak rms:", round(float(np.sqrt(np.mean((a.astype(np.float32)/32768)**2))),4))

from friday.voice.transcriber import *
import friday.voice.transcriber as tr
print("names in transcriber:", [n for n in dir(tr) if not n.startswith("_")][:15])
