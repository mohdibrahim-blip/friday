"""
record_friday.py

A simple recording utility for collecting FRIDAY wake-word training samples.

Records short WAV samples of the user saying "FRIDAY" with pauses between recordings.
Saves recordings to a dedicated training-data directory.
"""

import os
import sys
import sounddevice as sd
import numpy as np
import wave
import tempfile


def list_input_devices():
    """List available input devices."""
    print("Available input devices:")
    dev_count = sd.query_devices()
    dev_count = len(sd.query_devices())
    for i in range(dev_count):
        info = sd.query_devices(i)
        if info.get("max_input_channels", 0) > 0:
            print(f"  {i}: {info.get('name', f'Device {i}')}")
    return dev_count


def record_sample(duration=2.0, sample_rate=16000, channels=1):
    """Record a single audio sample."""
    print(f"Recording {duration}s of audio...")
    recording = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=channels,
        dtype=np.int16
    )
    sd.wait()  # Wait until recording is finished
    return recording


def save_wav(data, file_path, sample_rate=16000, channels=1):
    """Save audio data to a WAV file."""
    with wave.open(file_path, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(data.tobytes())
    print(f"Saved: {file_path}")


def is_silence(audio_data, threshold=100, min_silence_frames=3):
    """Check if audio data is silence based on amplitude.

    For 16-bit audio, values range from -32768 to 32767.
    An RMS below 100 typically indicates silence or very quiet recording.
    A common utterance should have RMS well above 200.
    """
    if len(audio_data) == 0:
        return True

    # Check if all samples are zero (definitive silence)
    if np.all(audio_data == 0):
        return True

    rms = np.sqrt(np.mean(audio_data.astype(np.float64) ** 2))

    # Also check the maximum absolute value - if it's very low, it's silence
    max_amp = np.max(np.abs(audio_data))

    return rms < threshold and max_amp < threshold * 2


def main():
    """Main recording utility."""
    sample_rate = 16000
    channels = 1
    record_duration = 2.0  # seconds per sample
    silence_threshold = 100  # for 16-bit int audio, RMS < 100 is silence
    num_samples = 10  # number of FRIDAY samples to record

    # Ensure sounddevice works
    try:
        dev_count = list_input_devices()
    except Exception as e:
        print(f"Error listing devices: {e}")
        dev_count = sd.query_devices()
        dev_count = len(dev_count)

    # Find a good input device
    default_device = sd.default.device[0]
    print(f"\nDefault input device: {sd.query_devices(default_device).get('name', 'Unknown')}")

    # Create training data directory
    training_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "training-data",
        "friday_awake"
    )
    os.makedirs(training_dir, exist_ok=True)
    print(f"\nSaving recordings to: {training_dir}")

    print("\n=== FRIDAY Wake-Word Recording Utility ===")
    print(f"Speak the word 'FRIDAY' {num_samples} times with pauses between recordings.")
    print("Each recording will be ~2 seconds.")
    print("Press Ctrl+C to quit early.\n")

    input("\nPress Enter to start recording your first sample...")

    recorded_files = []

    for i in range(num_samples):
        print(f"\n--- Recording sample {i+1} of {num_samples} ---")
        print("Speak 'FRIDAY' now...")

        # Record audio
        recording = record_sample(duration=record_duration, sample_rate=sample_rate, channels=channels)

        # Save to WAV file
        file_name = f"friday_{i+1:02d}.wav"
        file_path = os.path.join(training_dir, file_name)
        save_wav(recording, file_path, sample_rate=sample_rate, channels=channels)

        # Check if recording has meaningful audio
        if is_silence(recording, threshold=silence_threshold):
            print("⚠ WARNING: Recording appears to be silence. Please try again.")
            # Re-record
            recording = record_sample(duration=record_duration, sample_rate=sample_rate, channels=channels)
            save_wav(recording, file_path, sample_rate=sample_rate, channels=channels)

        recorded_files.append(file_path)

        if i < num_samples - 1:
            print(f"Pausing 1.5s before next recording...")
            sd.sleep(1500)

    print(f"\n=== Recording Complete ===")
    print(f"Recorded {len(recorded_files)} samples to {training_dir}")

    # List recorded files
    print("\nRecorded files:")
    for f in recorded_files:
        size = os.path.getsize(f)
        print(f"  {os.path.basename(f)} ({size} bytes)")

    # Verify recordings are usable
    print("\n=== Usability Check ===")
    valid_count = 0
    for f in recorded_files:
        try:
            with wave.open(f, 'r') as wf:
                frames = wf.readframes(wf.getnframes())
                if len(frames) > 0:
                    valid_count += 1
                    print(f"  ✓ {os.path.basename(f)}: Valid ({len(frames)} frames)")
                else:
                    print(f"  ✗ {os.path.basename(f)}: Empty file")
        except Exception as e:
            print(f"  ✗ {os.path.basename(f)}: Error - {e}")

    print(f"\n{valid_count} out of {len(recorded_files)} recordings are valid.")

    if valid_count < 3:
        print("⚚ WARNING: Very few valid recordings. You may need to re-record.")

    return recorded_files


if __name__ == "__main__":
    recorded_files = main()
    print("\nDone! You can now use these recordings for training.")