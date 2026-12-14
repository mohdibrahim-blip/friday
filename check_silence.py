from piper_tts import PiperVoice, SynthesisConfig
v = PiperVoice.load("en_GB-jenny_dioco-medium.onnx", config_path=None)
sr = v.config.sample_rate
text = "Hello there. I'm all set up, and ready whenever you are."
def dur(sil):
    cfg = SynthesisConfig(length_scale=0.9, noise_scale=0.667, noise_w_scale=0.8, sentence_silence=sil)
    return sum(len(c.audio_int16_array) for c in v.synthesize(text, cfg)) / sr
for s in (0.0, 0.25, 0.5):
    print("sentence_silence", s, "->", round(dur(s), 3), "seconds")
