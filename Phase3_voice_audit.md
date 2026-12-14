# Phase 3 — Voice System READ-ONLY AUDIT

**Purpose**: Comprehensive audit of existing voice architecture before Phase 3 implementation. No files modified, no installations performed.

## 1. RECORDER (`friday/voice/recorder.py`)

| Aspect | Status |
|---|---|
| **Microphone capture** | Uses `sounddevice (sd)` — PortAudio backend. Default device. |
| **Sample rate** | Configurable, default `16000 Hz` (standard for speech models). |
| **Channels** | Configurable, default `1` (mono). |
| **Format** | 16-bit PCM (`np.int16`, `wave.setsampwidth(2)`). |
| **Device selection** | No device selection — always uses default input device. No Windows microphone permissions handling. |
| **Reliability** | `sd.wait()` blocks until recording finishes. No error handling for device unavailable, stream errors, or permission denied. |
| **Resource usage** | Records into numpy array, writes to temp WAV. No explicit cleanup of temp files ( caller must delete). |
| **Missing** | - No device enumeration or selection<br>- No Windows microphone permission check<br>- No recording status indicator<br>- No explicit enable/disable control<br>- No timeout / auto-stop on silence<br>- No format validation or conversion |

## 2. TRANSCRIBER (`friday/voice/transcriber.py`)

| Aspect | Status |
|---|---|
| **Engine** | `moonshine` — an offline speech-to-text model by NVIDIA. |
| **Initialization** | `self.model = Moonshine()` — loads model on construction. No explicit model path or size selection. |
| **Accuracy / Latency** | Not measured in this codebase. Moonshine is a small ASR model (typically ~80MB, ~100–200ms latency on CPU, faster on GPU). |
| **Hardware compatibility** | Currently **not installed** in this environment (`ModuleNotFoundError: No module named 'moonshine'`). Requires `pip install moonshine` or equivalent. |
| **Missing** | - No fallback engine<br>- No GPU/CPU device selection<br>- No model size/weight path configuration<br>- No audio format validation before transcription<br>- No error handling for model load failure |

## 3. WAKE-WORD (`friday/voice/wakeword.py`)

| Aspect | Status |
|---|---|
| **Engine** | `openwakeword` — supports three pre-trained models: `hey_smart`, `hey_jarvis`, `alexa_blue`. |
| **Initialization** | `self.model = Model()` — loads the default (`hey_jarvis`) model. No configurable activation phrase in current code. |
| **Offline operation** | Yes — all processing local. |
| **Resource usage** | Runs in a `sd.InputStream` blocksize of 1280 samples @ 16kHz (~50ms chunks). CPU-bound; modest RAM. |
| **Activation phrase** | Hard-coded to one of the three pre-trained keywords; no user-configurable phrase. |
| **Detection threshold** | `score > 0.60` — fixed, not configurable in current code. |
| **Missing** | - No configurable activation phrase<br>- No hot-word training or custom models<br>- No pause/stop listening control beyond process kill<br>- No status display for listener<br>- No integration with recorder (wake-word just puts system into "listening" mode; separate recorder invocation needed)<br>- No VAD integration (runs forever in `while True` loop) |

## 4. VOICE ACTIVITY DETECTION (`friday/voice/vad.py`)

| Aspect | Status |
|---|---|
| **File** | `friday/voice/vad.py` — **exists but is empty** (system reminder). |
| **Implementation** | None. No VAD code present. |
| **Needed** | Full VAD implementation required to: <br>- Detect when user finishes speaking<br>- Define recording boundaries (start/stop thresholds)<br>- Integrate with recorder (auto-stop after silence)<br>- Support configurable silence timeout |

## 5. SPEAKER / TTS (`friday/voice/speaker.py`)

| Aspect | Status |
|---|---|
| **File** | `friday/voice/speaker.py` — **exists but is empty** (system reminder). |
| **Implementation** | None. No TTS engine configured. |
| **Candidates to evaluate** (per user request): |
| **Kokoro** | - Small (~25MB)<br>- Low latency (~100–200ms per phrase on CPU)<br>- Natural enough for assistant use<br>- Voice config: limited preset voices (american, british, etc.)<br>- Open-source, offline-capable<br>- Typically 16kHz output |
| **Piper** | - Medium (~100–200MB)<br>- Higher quality, more natural<br>- Slightly higher latency (~300–500ms on CPU)<br>- Voice config: many pre-trained voices; easy to train new ones<br>- Output typically 22kHz or 24kHz<br>- Good SSML support |
| **Comparison dimensions** (per user request): |
| - Naturalness: Piper > Kokoro |
| - Latency: Kokoro < Piper (both acceptable on 8GB VRAM/16GB RAM)<br>- Resource consumption: Kokoro < Piper (smaller model)<br>- Voice configurability: Piper > Kokoro |
| **Missing** | - No TTS engine selected or installed<br>- No implementation yet<br>- No voice configurability<br>- No integration with pipeline |

## 6. LISTENER AND PIPELINE (Flow Map)

```
┌─────────────┐
│  WakeWord    │  (openwakeword — fixed keyword)
└─────┬───────┘
      │ (puts system in "listening" state)
      ▼
┌─────────────┐
│  Recorder    │  (sounddevice — no VAD, manual duration)
└─────┬───────┘
      │ (WAV file)
      ▼
┌─────────────┐
│ Transcriber  │  (moonshine — not installed)
└─────┬───────┘
      │ (text)
      ▼
┌─────────────┐
│  Brain / Ask  │  (Friday.ask() — LLM routing)
└─────┬───────┘
      │ (response text)
      ▼
┌─────────────┐
│  Speaker / TTS│  (empty — no implementation)
└─────────────┘
```

### Integration Problems Identified

1. **No VAD** — recorder uses fixed duration, no silence detection
2. **No TTS** — speaker module empty; no spoken response pipeline
3. **Wake-word not integrated** with recorder/pipeline — `testvoice.py` spins `wake.wait()` forever, no auto-transition to recording
4. **No enable/disable control** — microphone has no visible status or explicit control
5. **Moonshine not installed** — transcriber import will fail at runtime
6. **openwakeword fixed keyword** — no configurable activation phrase
7. **No Windows microphone permissions handling**
8. **No status display** for listening state

### Existing Working Modules (Phase 2 unchanged)
- `friday/core/friday.py` — `Friday.ask()` with deterministic routing, MemoryGate, MemoryManager
- `friday/core/router.py` — fast deterministic routes (time, date, calculator)
- `friday/brain/brain.py` — `Brain.ask()` with MemoryManager + MemoryRetriever
- `friday/memory/gate.py` — skip prefixes (recently fixed with trailing spaces)
- `friday/memory/manager.py` — read-through cache
- `friday/memory/retriever.py` — ≤5 facts pass-through
- `friday/nlp/intent_classifier.py` — direct LLM.generate() classify (no Brain.ask double-call)
- `friday/services/app_service.py` — launch with UWP fallback (Phase 2 fix)
- `friday/services/app_indexer.py` — UWP-priority merge (Phase 2 fix)

### Proposed Dependencies (offline, no install yet)

| Package | Purpose | Size | Offline |
|---|---|---|---|
| `moonshine` | ASR (small model) | ~80MB | Yes (weights bundled) |
| `openwakeword` | Wake-word detection | ~50MB | Yes |
| `sounddevice` | Audio I/O (PortAudio) | varies | Yes |
| `numpy` | Audio arrays | standard | Yes |
| `piper-tts` | TTS (high quality) | ~200MB | Yes |
| `kokoro-tts` | TTS (small, fast) | ~25MB | Yes |
| `pyaudio` / `portaudio` | Audio backend (fallback) | varies | Yes |

**Do not install** any of the above during this audit.

### Recommended Implementation Sequence

| Phase | Action | Rationale |
|---|---|---|
| **1** | Implement VAD (`friday/voice/vad.py`) — silence detection, recording boundaries, auto-stop | Core missing piece; enables recorder to stop when user finishes speaking |
| **2** | Add enable/disable control + status display to listener | Requirement: "Microphone listening must have explicit enable/disable control and visible status" |
| **3** | Integrate wake-word with pipeline — from `WakeWord.wait()` transition to recording → transcribe → brain → speaker | Unifies the fragmented flow; current `testvoice.py` is a manual loop |
| **4** | Evaluate & select TTS engine (Kokoro vs Piper) — download weights, test latency/naturalness on RTX 5050 / 8GB VRAM / 16GB RAM | Both offline-capable; Kokoro for low resource, Piper for quality |
| **5** | Implement speaker TTS (`friday/voice/speaker.py`) — integrate with brain response path | Completes the pipeline: text → spoken response |
| **6** | Make wake-word phrase configurable; add optional Clap detection as independent module | Requirements: "Wake-word activation required; Clap detection optional and independently configurable" |
| **7** | Add Windows microphone permissions check and status display | Requirements: "No covert recording, audio transmission or unnecessary audio retention" |
| **8** | Full end-to-end testing: wake-word → speech → LLM response → TTS playback | Validate all pieces together |

### Expected Resource Requirements & Latency Bottlenecks

| Component | CPU | RAM | VRAM | Typical Latency |
|---|---|---|---|---|
| Wake-word (`openwakeword`) | Low (~5–10% one core) | ~100MB | 0MB | ~5–20ms per chunk |
| VAD (to be implemented) | Low (simple thresholds / energy) | ~50MB | 0MB | <5ms |
| Recorder (sounddevice) | Low (PortAudio callback) | ~50MB | 0MB | ~10ms per buffer |
| Moonshine ASR | Medium (small CNN) | ~500MB | 0MB (no NN in VRAM) | 100–200ms (CPU), ~30ms (GPU) |
| Kokoro TTS | Medium | ~200MB | ~50MB (tiny vocoder) | 100–200ms per phrase |
| Piper TTS | Medium–Heavy | ~500MB | ~100–200MB (small model) | 300–500ms per phrase |
| Ollama LLM (qwen3:8b) | Heavy | ~2–3GB | ~5.2GB (loaded) | 2–4s per turn (already measured in Phase 2) |

**Bottleneck**: Ollama LLM dominates per-turn latency (~3–5s). Wake-word, VAD, recorder, and ASR are all sub-second and negligible in comparison.

### Testing Strategy

| Level | Description |
|---|---|
| **Unit** | - VAD: silence detection thresholds, speech/non-speech classification<br>- Recorder: WAV format correctness, duration accuracy<br>- Wake-word: model loading, prediction output shape |
| **Integration** | - Wake-word → recorder start → VAD stop → transcriber → brain route → speaker output<br>- Enable/disable toggle transitions all states cleanly |
| **Hardware** | - Test on RTX 5050 laptop: 8GB VRAM, 16GB RAM<br>- Verify no VRAM overflow with Kokoro/Piper selections<br>- Measure cold-start vs warm-model latency |
| **Edge cases** | - No microphone present<br>- Microphone permission denied<br>- Silence at start of utterance<br>- Very long utterance (timeout)<br>- Overlapping speech / background noise<br>- Concurrent text-chat without microphone |
| **Acceptance** | - Wake-word activates listening state<br>- User speaks → recording stops automatically<br>- Transcription returns within 500ms (ASR) + <5s (LLM)<br>- Assistant speaks response via selected TTS<br>- "Disable microphone" visible and functional<br>- Text `Friday.ask()` works without microphone attached |

### Non-Functional Requirements (from user prompt)

| Requirement | Status / Action |
|---|---|
| **Fully offline** | All components can be offline; no cloud dependencies if models packaged locally |
| **Wake-word activation required** | Yes — `openwakeword` provides fixed keyword; make configurable later |
| **Clap detection optional & independently configurable** | Not present — would be separate module; keep disabled by default |
| **Microphone enable/disable with visible status** | Missing — implement as first-class control |
| **No covert recording, no audio transmission, no unnecessary retention** | Design dictates: record only on wake-word, auto-stop via VAD, explicit delete of temp WAV files |
| **Text interaction works without microphone** | Already working — `Friday.ask()` deterministic routes (time/date/calc) and Brain route function independently |
| **Low resource usage on RTX 5050 (8GB VRAM, 16GB RAM)** | Kokoro TTS fits comfortably; Piper fits but uses ~100–200MB VRAM; Moonshine ASR uses 0VRAM (CPU); wake-word uses 0VRAM |
| **Preserve existing working modules** | All Phase 2 changes left untouched — this audit addsitive only |

---
**Audit end.** No files modified, no installations performed. Review the architecture map, component status, and recommended sequence. Awaiting approval of implementation plan before Phase 3 begins.