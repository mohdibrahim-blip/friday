import wave, glob, os, tempfile
import numpy as np
files = sorted(glob.glob(os.path.join(tempfile.gettempdir(), "friday_recording_*.wav")))
for f in files:
    with wave.open(f) as w:
        sr = w.getframerate(); n = w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    step = sr // 10
    rms = [float(np.sqrt(np.mean(a[i:i+step] ** 2))) for i in range(0, len(a), step)]
    print(os.path.basename(f), f"{len(a)/sr:.2f}s", "peak rms", f"{max(rms):.4f}")
    print("  rms per 0.1s:", " ".join(f"{r:.3f}" for r in rms))
