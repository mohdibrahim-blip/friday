import time, json, urllib.request
def ask(think):
    body = json.dumps({"model":"qwen3:8b","stream":False,"think":think,
        "messages":[{"role":"user","content":"What is 2 plus 2?"}]}).encode()
    req = urllib.request.Request("http://localhost:11434/api/chat", body, {"Content-Type":"application/json"})
    t = time.time(); r = json.load(urllib.request.urlopen(req, timeout=300))
    return round(time.time()-t,1), r["message"]["content"][:80]
ask(False)  # warm-up, loads model
print("think=True :", ask(True))
print("think=False:", ask(False))

from piper_tts import PiperVoice, SynthesisConfig
v = PiperVoice.load("en_GB-jenny_dioco-medium.onnx", config_path=None)
cfg = SynthesisConfig(length_scale=0.9, noise_scale=0.667, noise_w_scale=0.8, sentence_silence=0.25)
text = "Two plus two equals four. It is one of the first sums people learn, and it is always correct."
t = time.time(); n = sum(len(c.audio_int16_array) for c in v.synthesize(text, cfg))
print("piper synth time:", round(time.time()-t,2), "s for", round(n/v.config.sample_rate,1), "s of audio")
