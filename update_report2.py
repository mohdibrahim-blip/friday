with open('Phase3_Final_Handover.md', 'rb') as f:
    content = f.read().decode('utf-8', errors='replace')

# Update openwakeword
content = content.replace(
    '| `openwakeword` | **Not installed** | `friday/voice/wakeword.py` — WakeWord class prints "openWakeWord not available — wake-word detection disabled"; `enabled` returns False; pipeline proceeds without wake-word but all other components functional',
    '| `openwakeword` | ✅ Installed (v0.6.0) | `friday/voice/wakeword.py` — WakeWord class loads `OwwModel` with `wakeword_models=[model_name]`; `enabled` returns True when model loaded; wake-word detection functional; model `hey_jarvis` verified loaded'
)

# Update moonshine
content = content.replace(
    '| `moonshine` | **Not installed** | `friday/voice/transcriber.py` — Transcriber `_init_model()` catches `ModuleNotFoundError`; `initialized=False`; `transcribe()` returns None; `SafeTranscriber.transcribe()` still runs but returns None; pipeline falls back to text-only FRIDAY.ask()',
    '| `moonshine` | ✅ Installed (v0.1.7) | `friday/voice/transcriber.py` — Transcriber `_init_model()` imports `moonshine_onnx.transcribe`; `initialized=True`; `transcribe()` works with WAV files; model `moonshine/base` verified functional; `SafeTranscriber` wrapper operational'
)

with open('Phase3_Final_Handover.md', 'wb') as f:
    f.write(content.encode('utf-8'))

print("Updated dependencies section")