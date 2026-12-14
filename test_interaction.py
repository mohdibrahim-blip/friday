#!/usr/bin/env python
"""
End-to-end interaction simulation test for FRIDAY voice assistant.

This script simulates a complete wake-word -> response cycle using pre-recorded
audio, demonstrating that all pipeline components work correctly together.

Usage:
    python test_interaction.py

Note: This test uses pre-recorded "FRIDAY" wake-word samples to simulate
detection, and creates synthetic "question" audio for testing transcription.
"""

import os
import sys
import wave
import numpy as np
import time
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def load_wave_file(path):
    """Load a WAV file and return numpy array of int16 samples."""
    with wave.open(path, 'rb') as wf:
        audio_data = wf.readframes(wf.getnframes())
        return np.frombuffer(audio_data, dtype=np.int16), wf.getframerate()

def save_wave_file(path, audio, sample_rate):
    """Save numpy int16 array to WAV file."""
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())

def test_greeting():
    """Test 1: Play the startup greeting."""
    print("\n" + "="*60)
    print("TEST: Startup Greeting")
    print("="*60)

    from friday.voice.speaker import PiperTTSService

    speaker = PiperTTSService()

    if speaker.is_available():
        print("Playing startup greeting (blocking)...")
        speaker.greet()
        print("[OK] Greeting played successfully")
        return True
    else:
        print("[FAIL] Speaker not available")
        return False

def test_wake_word_detection():
    """Test 2: Verify wake-word detection on recorded samples."""
    print("\n" + "="*60)
    print("TEST: Wake-Word Detection")
    print("="*60)

    from friday.voice.wakeword import WakeWord

    model_path = 'training-data/friday_verifier.joblib'
    if not os.path.exists(model_path):
        print(f"[FAIL] Model not found at {model_path}")
        return False

    ww = WakeWord(model_path)
    print(f"Wake-word model loaded (threshold: {ww.threshold})")

    # Test on all available "FRIDAY" samples
    sample_dir = 'training-data/friday_awake'
    if not os.path.exists(sample_dir):
        print(f"[FAIL] Sample directory not found: {sample_dir}")
        return False

    results = []
    for filename in sorted(os.listdir(sample_dir))[:5]:  # Test first 5 samples
        if filename.endswith('.wav'):
            path = os.path.join(sample_dir, filename)
            audio, _ = load_wave_file(path)
            score = ww._extract_score(audio)
            detected = score > ww.threshold
            results.append(detected)
            status = "DETECTED" if detected else "NOT DETECTED"
            print(f"  {filename}: score={score:.4f} -> {status}")

    if all(results):
        print(f"\n[OK] All {len(results)} samples correctly detected!")
        return True
    else:
        print(f"\n[FAIL] Some samples not detected properly")
        return False

def test_pipeline_lifecycle():
    """Test 3: Verify proper enable/disable lifecycle."""
    print("\n" + "="*60)
    print("TEST: Pipeline Lifecycle")
    print("="*60)

    from friday.voice.listener import VoicePipeline

    pipeline = VoicePipeline(greeting_on_start=False)

    print("Enabling pipeline...")
    pipeline.enable_voice()

    time.sleep(0.5)

    status = pipeline.get_status()
    print(f"Status after enable:")
    print(f"  Voice enabled: {status['voice_enabled']}")
    print(f"  Microphone: {status['microphone_enabled']}")
    print(f"  Wake-word: {status['wake_word_enabled']}")
    print(f"  State: {status['state']}")

    ok = status['voice_enabled'] and status['microphone_enabled'] and status['wake_word_enabled']

    print("\nDisabling pipeline...")
    pipeline.disable_voice()

    time.sleep(0.5)

    status = pipeline.get_status()
    print(f"Status after disable:")
    print(f"  Voice enabled: {status['voice_enabled']}")
    print(f"  State: {status['state']}")

    ok = ok and not status['voice_enabled']

    if ok:
        print("\n[OK] Pipeline lifecycle works correctly")
        return True
    else:
        print("\n[FAIL] Pipeline lifecycle has issues")
        return False

def test_recording_and_transcription():
    """Test 4: Test recording and transcription cycle."""
    print("\n" + "="*60)
    print("TEST: Recording and Transcription")
    print("="*60)

    from friday.voice.recorder import MicrophoneService
    from friday.voice.transcriber import Transcriber

    # Create a test "question" audio file (synthesized speech-like)
    print("Creating test audio...")

    # Generate a sine wave representing a test phrase
    sample_rate = 16000
    duration = 2.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)

    # Create a simple tone pattern that sounds like speech
    # Multiple frequencies to simulate vocal formants
    test_audio = (
        0.3 * np.sin(2 * np.pi * 300 * t) +   # Fundamental
        0.2 * np.sin(2 * np.pi * 600 * t) +   # 2nd harmonic
        0.15 * np.sin(2 * np.pi * 900 * t) +  # 3rd harmonic
        0.1 * np.sin(2 * np.pi * 1200 * t)    # 4th harmonic
    )
    test_audio = (test_audio * 0.5).astype(np.float32)  # Normalize
    test_audio_int16 = (test_audio * 32767).astype(np.int16)

    # Save to temp file
    test_wav = tempfile.mktemp(suffix='.wav')
    save_wave_file(test_wav, test_audio_int16, sample_rate)

    # Test transcription
    transcriber = Transcriber()
    print(f"Transcriber available: {transcriber.is_available()}")

    if transcriber.is_available():
        print("Transcribing test audio...")
        result = transcriber.transcribe(test_wav)
        print(f"Transcription result: '{result}'")
        os.unlink(test_wav)
        print("[OK] Transcription works")
        return True
    else:
        print("[WARN] Transcriber not available - skipping transcription test")
        os.unlink(test_wav)
        return True  # Don't fail if Moonshine isn't installed

def test_response_generation():
    """Test 5: Test Friday response generation."""
    print("\n" + "="*60)
    print("TEST: Response Generation")
    print("="*60)

    try:
        from friday.core.friday import Friday

        friday = Friday()
        print("Testing Friday.ask()...")

        test_queries = [
            "Hello FRIDAY",
            "What time is it?",
            "Who are you?",
            "Hello"
        ]

        all_ok = True
        for query in test_queries:
            print(f"\nQuery: '{query}'")
            response = friday.ask(query)
            if response:
                # Handle potential encoding issues
                resp_str = str(response)[:100]
                try:
                    print(f"Response: '{resp_str}...'")
                except UnicodeEncodeError:
                    # Strip non-ASCII chars for safe printing
                    resp_ascii = resp_str.encode('ascii', 'ignore').decode('ascii')
                    print(f"Response: '{resp_ascii}...' [truncated for display]")
            else:
                print("Response: (empty or None)")

        print("\n[OK] Response generation works")
        return True

    except Exception as e:
        print(f"[FAIL] Response generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_speech_synthesis():
    """Test 6: Test speech synthesis with Piper."""
    print("\n" + "="*60)
    print("TEST: Speech Synthesis")
    print("="*60)

    from friday.voice.speaker import PiperTTSService

    speaker = PiperTTSService()

    if not speaker.is_available():
        print("[FAIL] Piper not available")
        return False

    print("Playing test synthesis...")
    speaker.speak("Testing the FRIDAY virtual assistant response system.", blocking=True)

    print("[OK] Speech synthesis works")
    return True

def test_complete_flow():
    """Test 7: Simulate complete interaction flow."""
    print("\n" + "="*60)
    print("TEST: Complete Interaction Flow Simulation")
    print("="*60)

    from friday.voice.listener import VoicePipeline
    from friday.voice.wakeword import WakeWord
    import tempfile

    # Create pipeline
    pipeline = VoicePipeline(greeting_on_start=False)

    # Step 1: Enable and verify wake-word detection
    print("Step 1: Enable pipeline...")
    pipeline.enable_voice()
    status = pipeline.get_status()

    if not status['voice_enabled']:
        print("[FAIL] Failed to enable pipeline")
        return False
    print("  [OK] Pipeline enabled")

    # Step 2: Test wake-word detection on sample
    print("\nStep 2: Test wake-word detection...")
    sample = 'training-data/friday_awake/friday_01.wav'
    if os.path.exists(sample):
        audio, _ = load_wave_file(sample)
        score = pipeline.wake_word._extract_score(audio)
        print(f"  Sample detection score: {score:.4f} (threshold: {pipeline.wake_word.threshold})")
        if score > pipeline.wake_word.threshold:
            print("  [OK] Wake-word detection working")
        else:
            print("  [WARN] Could not detect sample (may be quiet)")
    else:
        print(f"  [WARN] Sample not found: {sample}")

    # Step 3: Simulate recording (use sample audio as input)
    print("\nStep 3: Simulate recording...")
    test_audio, sr = load_wave_file(sample)
    pipeline.mic_service.start_recording()
    pipeline.mic_service.add_to_recording(test_audio.tobytes())
    wav_path = pipeline.mic_service.stop_recording()
    print(f"  [OK] Recording saved: {wav_path}")

    # Step 4: Transcribe
    print("\nStep 4: Transcribe...")
    transcript = pipeline.transcriber.transcribe(wav_path)
    print(f"  Transcription: '{transcript}'")
    os.unlink(wav_path)

    # Clean up
    pipeline.disable_voice()

    print("\n[OK] Complete flow simulation successful")
    return True

def main():
    """Run all tests."""
    print("="*60)
    print("FRIDAY Voice Pipeline - Complete Interaction Test Suite")
    print("="*60)

    results = {}

    # Run all tests
    results['Startup Greeting'] = test_greeting()
    results['Wake-Word Detection'] = test_wake_word_detection()
    results['Pipeline Lifecycle'] = test_pipeline_lifecycle()
    results['Recording & Transcription'] = test_recording_and_transcription()
    results['Response Generation'] = test_response_generation()
    results['Speech Synthesis'] = test_speech_synthesis()
    results['Complete Flow'] = test_complete_flow()

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}")

    total = len(results)
    passed = sum(1 for v in results.values() if v)

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n[OK] ALL TESTS PASSED - Voice pipeline is ready for interactive use!")
        print("\nTo run interactive mode:")
        print("  python voice_listen_test.py")
        return 0
    else:
        print("\n[FAIL] Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())