"""
friday/voice/recorder.py

Records audio from microphone and saves as WAV file for transcription.
Single microphone owner with callback-based InputStream and frame queues.
"""

import os
import tempfile
import wave
import threading
import queue
import time
import numpy as np
import sounddevice as sd
from pathlib import Path


class MicrophoneService:
    """Manages microphone capture with proper lifecycle management.

    This service is the SINGLE OWNER of the audio input stream.
    It uses a callback-based InputStream to feed frames to multiple consumers:
    - Wake-word queue (when in standby)
    - Recording queue (when in conversation/recording)
    """

    def __init__(self, sample_rate: int = 16000, channels: int = 1, blocksize: int = 800):
        """Initialize the microphone service.

        Args:
            sample_rate: Audio sample rate in Hz (default 16000)
            channels: Number of audio channels (default 1)
            blocksize: Frames per callback (default 800 = 50ms at 16kHz)
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.blocksize = blocksize
        self._device_id = sd.default.device[0]  # Default input device

        # Internal state
        self._stream = None
        self._enabled = False
        self._stop_event = threading.Event()

        # Frame queues for different consumers
        self._wakeword_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=100)
        self._recording_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=100)

        # Current mode: "wakeword", "recording", or "none"
        self._mode = "none"
        self._mode_lock = threading.Lock()

        # Lock for stream operations
        self._stream_lock = threading.Lock()

        # Statistics
        self._frames_dropped = 0
        self._total_frames = 0

    @property
    def enabled(self) -> bool:
        """Check if microphone service is enabled."""
        return self._enabled and self._stream is not None and self._stream.active

    def enable(self):
        """Enable microphone capture - starts the callback-based InputStream."""
        with self._stream_lock:
            if self._enabled and self._stream is not None and self._stream.active:
                return  # Already enabled

            self._stop_event.clear()

            try:
                self._stream = sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    device=self._device_id,
                    dtype=np.int16,
                    blocksize=self.blocksize,
                    callback=self._audio_callback,
                )
                self._stream.start()
                self._enabled = True
                print("MicrophoneService enabled (callback-based stream)")
            except Exception as e:
                print(f"Could not enable microphone: {e}")
                self._enabled = False
                self._stream = None
                raise

    def disable(self):
        """Disable microphone capture and stop all recording."""
        with self._stream_lock:
            if not self._enabled and self._stream is None:
                return  # Already disabled - idempotent

            # Signal stop to callback
            self._stop_event.set()
            self._enabled = False

            if self._stream is not None:
                try:
                    self._stream.stop()
                    self._stream.close()
                except Exception:
                    pass
                self._stream = None

            # Clear queues
            self._clear_queues()
            self._mode = "none"

            print("MicrophoneService disabled")

    def _clear_queues(self):
        """Clear all frame queues."""
        for q in (self._wakeword_queue, self._recording_queue):
            while not q.empty():
                try:
                    q.get_nowait()
                except queue.Empty:
                    break

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for the InputStream - distributes frames to queues based on mode."""
        if status:
            print(f"Microphone callback status: {status}")

        if self._stop_event.is_set():
            return

        self._total_frames += 1

        # Make a copy of the audio data (indata is reused by sounddevice)
        audio_frame = indata.copy().flatten()  # shape: (frames,)

        # Distribute based on current mode
        with self._mode_lock:
            mode = self._mode

        if mode == "wakeword":
            try:
                self._wakeword_queue.put_nowait(audio_frame)
            except queue.Full:
                self._frames_dropped += 1
        elif mode == "recording":
            try:
                self._recording_queue.put_nowait(audio_frame)
            except queue.Full:
                self._frames_dropped += 1
        # If mode is "none", frames are dropped (mic gating during playback)

    def set_mode(self, mode: str):
        """Set the current microphone mode.

        Args:
            mode: One of "wakeword", "recording", "none"
        """
        valid_modes = ("wakeword", "recording", "none")
        if mode not in valid_modes:
            raise ValueError(f"Invalid mode: {mode}. Must be one of {valid_modes}")

        with self._mode_lock:
            self._mode = mode
            print(f"MicrophoneService mode: {mode}")

        # Clear the queue that's no longer active
        if mode == "wakeword":
            self._clear_recording_queue()
        elif mode == "recording":
            self._clear_wakeword_queue()
        elif mode == "none":
            self._clear_queues()

    def _clear_wakeword_queue(self):
        while not self._wakeword_queue.empty():
            try:
                self._wakeword_queue.get_nowait()
            except queue.Empty:
                break

    def _clear_recording_queue(self):
        while not self._recording_queue.empty():
            try:
                self._recording_queue.get_nowait()
            except queue.Empty:
                break

    def get_wakeword_frame(self, timeout: float = 0.1) -> np.ndarray | None:
        """Get next frame for wake-word detection.

        Returns:
            Flattened audio frame (int16) or None on timeout
        """
        try:
            return self._wakeword_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def get_recording_frame(self, timeout: float = 0.1) -> np.ndarray | None:
        """Get next frame for recording.

        Returns:
            Flattened audio frame (int16) or None on timeout
        """
        try:
            return self._recording_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def start_recording(self):
        """Start recording mode - switches queue to recording."""
        self.set_mode("recording")

    def stop_recording(self):
        """Stop recording mode - switches back to wakeword or none."""
        self.set_mode("none")

    def get_stats(self) -> dict:
        """Get microphone statistics."""
        return {
            "total_frames": self._total_frames,
            "frames_dropped": self._frames_dropped,
            "wakeword_queue_size": self._wakeword_queue.qsize(),
            "recording_queue_size": self._recording_queue.qsize(),
            "mode": self._mode,
        }

    def save_debug_recording(self, audio_frames: list, duration: float, peak_rms: float, reason: str = "failed"):
        """Save a debug WAV recording for troubleshooting.

        Args:
            audio_frames: List of audio frames
            duration: Duration in seconds
            peak_rms: Peak RMS energy
            reason: Reason for saving (e.g., "no_speech", "empty_transcript")
        """
        debug_dir = Path("debug_recordings")
        debug_dir.mkdir(exist_ok=True)

        # Clean up old files (keep max 10)
        existing = sorted(debug_dir.glob("debug_*.wav"), key=lambda p: p.stat().st_mtime)
        for old_file in existing[:-10]:
            try:
                old_file.unlink()
            except Exception:
                pass

        # Save new debug file
        import time
        timestamp = int(time.time())
        wav_path = debug_dir / f"debug_{reason}_{duration:.1f}s_rms{peak_rms:.4f}_{timestamp}.wav"

        if audio_frames:
            audio_data = np.concatenate(audio_frames, axis=0)
            with wave.open(str(wav_path), 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_data.tobytes())
            print(f"Saved debug recording: {wav_path} ({duration:.2f}s, peak RMS: {peak_rms:.4f})")


class Recorder:
    """Legacy recorder for backward compatibility - will be removed."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        print("WARNING: Recorder class is deprecated and will be removed")

    def record(self, duration: float = 5.0) -> str:
        """
        Record audio for specified duration and save to temporary WAV file.
        Returns the path to the WAV file.
        """
        print(f"Recording for {duration}s...")

        # Record audio
        audio = sd.rec(
            int(duration * self.sample_rate),
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=np.int16,
        )
        sd.wait()  # Wait until recording is finished

        # Save to temporary WAV file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            wav_path = f.name

        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit = 2 bytes
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio.tobytes())

        print(f"Saved recording to {wav_path}")
        return wav_path