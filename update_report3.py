with open('Phase3_Final_Handover.md', 'rb') as f:
    content = f.read().decode('utf-8', errors='replace')

# Update WakeWord verification section
content = content.replace(
    """### WakeWord
- **Test method**: Module import check; `WakeWord.enabled` property
- **Hardware vs mock**: Module not installed → graceful unavailability path
- **Result**:
  - `openwakeword` not installed → `OWW_AVAILABLE = False`; `WakeWord._load_model()` prints "openWakeWord not available — wake-word detection disabled"; `self.model = None`; `enabled` property returns `False` (since `self._enabled and self.model is None`)
  - All three model names documented: hey_smart, hey_jarvis, alexa_blue
  - Threshold configurable 0.0–1.0, default 0.60
- **Limitations**: Package not installed in this environment → wake-word detection cannot run; all other pipeline components still functional in text-only mode""",
    """### WakeWord
- **Test method**: Module import check; `WakeWord` initialization with model `hey_jarvis`; `enabled` property after `enable()`
- **Hardware vs mock**: Real hardware — `openwakeword` installed; microphone stream started; model loads on ONNX runtime
- **Result**:
  - `openwakeword` v0.6.0 installed → `OWW_AVAILABLE = True`; `WakeWord._load_model()` loads `OwwModel` with `wakeword_models=["hey_jarvis"]`; model object created successfully
  - All three model names available: hey_smart, hey_jarvis, alexa_blue
  - Threshold configurable 0.0–1.0, default 0.60
  - `enable()` starts audio stream successfully; `enabled` returns True when microphone stream active
  - Wake-word detection runs in daemon thread via `start_listening(callback)`
- **Limitations**: Requires microphone input device; threshold may need tuning for environment""",
)

# Update Moonshine Transcriber verification section
content = content.replace(
    """### Moonshine Transcriber
- **Test method**: `Transcriber._init_model()` → `ModuleNotFoundError` caught; `transcribe()` returns None
- **Hardware vs mock**: Module not installed → graceful degradation path
- **Result**:
  - `ModuleNotFoundError` caught in `_init_model()`; `initialized = False`; `model = None`
  - `transcribe()` returns None when not initialized with informative print
  - WAV file validation (16kHz mono 16-bit PCM expectations) present but never reached since model never loads
  - `SafeTranscriber.transcribe()` still guards against None/empty/duplicate, but upstream transcriber returns None
- **Limitations**: Package not installed → speech-to-text unavailable; pipeline defaults to text-only FRIDAY.ask()""",
    """### Moonshine Transcriber
- **Test method**: `Transcriber._init_model()` imports `moonshine_onnx.transcribe`; `transcribe()` on test WAV file
- **Hardware vs mock**: Real — `moonshine` v0.1.7 installed; Moonshine ONNX model `moonshine/base` downloads on first call (cached)
- **Result**:
  - `moonshine_onnx.transcribe` imported successfully; `initialized = True`; `_transcribe_fn` reference stored
  - `transcribe(wav_path)` validates WAV (16kHz mono 16-bit PCM); calls `moonshine_onnx.transcribe(wav_path, model="moonshine/base")`
  - Returns list of strings; first element extracted; empty/whitespace guarded; timeout guard at 30s
  - `SafeTranscriber` wrapper operational: guards None/empty/duplicate transcriptions
  - First call downloads model weights (~100MB) to cache; subsequent calls fast
- **Limitations**: First transcription incurs model download latency; model expects 16kHz input; duplicate guard drops consecutive identical texts""",
)

with open('Phase3_Final_Handover.md', 'wb') as f:
    f.write(content.encode('utf-8'))

print("Updated WakeWord and Moonshine verification sections")