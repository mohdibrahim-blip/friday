"""
friday/voice/wakeword.py

Wake-word detection using openWakeWord embeddings + custom sklearn classifier.
The default and only activation phrase is "FRIDAY" (without "Hey").

Wake-word detection now runs on frames provided by MicrophoneService
via a callback-based InputStream - NO LONGER creates its own InputStream.

For FRIDAY wake-word:
- Train a classifier model using: python train_friday.py
- Record samples using: python record_friday.py
- Place the trained .joblib file at training-data/friday_verifier.joblib
- Say "FRIDAY" to activate (no "Hey" prefix required)

The wake-word system uses an embedding-based classifier trained
on your voice saying "FRIDAY", using openWakeWord's speaker embeddings.
"""

import os
import time
import threading
import numpy as np
import pickle
import wave

try:
    from openwakeword.utils import AudioFeatures
    OWW_AVAILABLE = True
except ImportError:
    OWW_AVAILABLE = False

# Default FRIDAY verifier model path
DEFAULT_FRIDAY_MODEL = "training-data/friday_verifier.joblib"


class WakeWord:
    """Wake-word detection using openWakeWord embeddings + custom classifier.

    Default activation phrase is "FRIDAY" (no "Hey" prefix).
    Detection runs on frames provided by MicrophoneService.
    Model is loaded once on initialization and reused for all inference.

    Uses openWakeWord's AudioFeatures to extract embeddings, then applies
    a trained sklearn classifier to detect "FRIDAY".
    """

    # Detection parameters
    DEFAULT_THRESHOLD = 0.60
    DEFAULT_SAMPLE_RATE = 16000
    EMBEDDING_WINDOW = 32000  # 2 seconds at 16kHz (required for embedding extraction)
    SLIDE_INTERVAL = 800      # Check every 50ms (800 samples)
    DEBOUNCE_TIME = 0.5       # Seconds to wait after detection

    def __init__(
        self,
        model_name: str | None = None,
        threshold: float = 0.60,
        greeting_on_start: bool = False,
    ):
        """
        Initialize wake-word detection for "FRIDAY" activation.

        Args:
            model_name: Path to a custom verifier model (.joblib file) for "FRIDAY".
                If None, defaults to the standard FRIDAY verifier model.
            threshold: Score threshold for wake-word detection (0.0-1.0).
                Lower = more sensitive. Default 0.60.
            greeting_on_start: If True, plays startup greeting after initialization.
        """
        self.threshold = threshold

        # Detection timing
        self.window_size = self.EMBEDDING_WINDOW
        self.slide_interval = self.SLIDE_INTERVAL
        self.debounce_time = self.DEBOUNCE_TIME

        # Model components
        self._classifier = None  # sklearn model
        self._scaler = None      # StandardScaler
        self._embedding_extractor = None  # AudioFeatures
        self._model_path = None

        # Audio buffer for sliding window
        self._audio_buffer = np.zeros(self.window_size, dtype=np.int16)
        self._samples_read = 0

        # Greeting settings
        self._greeting_on_start = greeting_on_start

        # Audio stream state - NO LONGER creates own InputStream
        self._enabled = False
        self._detection_callback = None
        self._ww_scanning = False  # Track if start_listening is active

        # Resolve model path and load
        final_model = model_name if model_name else DEFAULT_FRIDAY_MODEL
        self._load_model(final_model)

        # Play greeting if requested
        if self._greeting_on_start and self.model is not None:
            self._play_startup_greeting()

    @property
    def model(self):
        """Return the classifier for compatibility."""
        return self._classifier

    @property
    def model_name(self) -> str:
        """Return the model name."""
        return "FRIDAY (custom embeddings classifier)"

    @property
    def is_custom_friday(self) -> bool:
        """Returns True if using the custom FRIDAY verifier model."""
        return self._classifier is not None

    @property
    def enabled(self) -> bool:
        """Check if wake-word detection is enabled."""
        return self._enabled and self._classifier is not None

    def _load_model(self, model_path: str):
        """Load the sklearn classifier model."""
        self._model_path = model_path

        if not os.path.isfile(model_path):
            print(f"ERROR: Custom verifier model not found: '{model_path}'")
            print("  Train a FRIDAY wake-word model with: python train_friday.py")
            print("  Record samples with: python record_friday.py")
            return

        try:
            # Load the sklearn pipeline (includes scaler + classifier)
            with open(model_path, "rb") as f:
                self._classifier = pickle.load(f)

            # Extract the scaler from the pipeline
            if hasattr(self._classifier, 'named_steps'):
                self._scaler = self._classifier.named_steps.get('scaler')
                self._clf = self._classifier.named_steps.get('clf')
            else:
                self._scaler = None
                self._clf = self._classifier

            # Initialize the embedding extractor
            if OWW_AVAILABLE:
                self._embedding_extractor = AudioFeatures(device='cpu')

            print(f"Loading FRIDAY embedding-based classifier from: {model_path}")
            print("  Custom FRIDAY verifier model loaded successfully!")

        except Exception as e:
            print(f"Failed to load custom verifier model: {e}")
            self._classifier = None
            self._scaler = None

    def set_model(self, model_path: str):
        """Change the wake-word model at runtime."""
        self._load_model(model_path)

    def set_threshold(self, threshold: float):
        """Change the detection sensitivity threshold."""
        self.threshold = max(0.0, min(1.0, threshold))
        print(f"Wake-word threshold set to {self.threshold}")

    # ---- Enable / Disable ----

    def enable(self):
        """Enable wake-word detection. Does NOT start any stream - uses MicService frames."""
        if self._enabled or self._classifier is None:
            return
        self._enabled = True
        print("Wake-word detection enabled (waiting for frames from MicrophoneService)")

    def disable(self):
        """Disable wake-word detection."""
        self._ww_scanning = False
        if not self._enabled:
            return  # Already disabled - idempotent
        self._enabled = False
        print("Wake-word detection disabled")

    def pause(self):
        """Pause wake-word detection temporarily without closing stream.

        Use this when transitioning to recording mode to avoid
        audio feedback/echo, then call resume() when ready to listen again.
        """
        if not self._ww_scanning:
            return  # Already paused
        self._ww_scanning = False
        print("Wake-word detection paused")

    def resume(self):
        """Resume wake-word detection after a pause."""
        if not self._enabled:
            self.enable()  # Re-enable if needed
        if self._classifier is not None:
            # Reset buffer for fresh detection
            self._audio_buffer = np.zeros(self.window_size, dtype=np.int16)
            self._samples_read = 0
            self._ww_scanning = True
            print("Wake-word detection resumed")

    def _play_startup_greeting(self):
        """Play startup greeting using Piper TTS."""
        try:
            from friday.voice.speaker import PiperTTSService
            speaker = PiperTTSService(
                length_scale=0.90,
                sentence_silence=0.25,
                noise_scale=0.667,
                noise_w=0.8,
            )
            greeting = "Hello there. I'm all set up, and ready whenever you are."
            print("Playing startup greeting...")
            speaker.speak(greeting)
        except Exception as e:
            print(f"Could not play startup greeting: {e}")

    def speak(self, text: str):
        """Speak text using Piper TTS."""
        try:
            from friday.voice.speaker import PiperTTSService
            speaker = PiperTTSService(
                length_scale=0.90,
                sentence_silence=0.25,
                noise_scale=0.667,
                noise_w=0.8,
            )
            speaker.speak(text)
        except Exception as e:
            print(f"Could not speak: {e}")

    def _update_buffer(self, audio_chunk: np.ndarray):
        """Update the rolling audio buffer with new samples.

        Handles variable-length audio chunks by keeping only the most recent
        EMBEDDING_WINDOW samples (2 seconds at 16kHz).
        """
        if audio_chunk is None or len(audio_chunk) == 0:
            return

        # Concatenate new audio to existing buffer and keep only the last window_size samples
        new_total = np.concatenate([self._audio_buffer, audio_chunk])
        self._audio_buffer = new_total[-self.window_size:]
        self._samples_read += len(audio_chunk)

    def _extract_score(self, audio_chunk: np.ndarray = None) -> float:
        """Extract a FRIDAY detection score from the audio buffer.

        Uses a sliding window approach: read small chunks and buffer them,
        then extract embeddings from the last 2 seconds when checking.
        """
        if audio_chunk is not None and len(audio_chunk) > 0:
            self._update_buffer(audio_chunk)

        if self._embedding_extractor is None or self._classifier is None:
            return 0.0

        try:
            # Use the buffered audio for embedding extraction
            buffered_audio = self._audio_buffer.astype(np.int16)

            # Extract embeddings from the 2-second window
            embeddings = self._embedding_extractor._get_embeddings(buffered_audio)

            # Average the embeddings across segments
            if embeddings.ndim == 2 and embeddings.shape[0] > 0:
                avg_embedding = embeddings.mean(axis=0).reshape(1, -1)
            else:
                return 0.0

            # Get prediction probability
            if hasattr(self._classifier, 'predict_proba'):
                proba = self._classifier.predict_proba(avg_embedding)[0]
                # Return probability of being FRIDAY (class 1)
                return float(proba[1])
            else:
                # Fallback: use predict directly
                return float(self._classifier.predict(avg_embedding)[0])

        except Exception as e:
            return 0.0

    def process_frame(self, audio_frame: np.ndarray) -> bool:
        """Process a single audio frame from MicrophoneService.

        Args:
            audio_frame: Flattened audio frame (int16) from MicrophoneService

        Returns:
            True if wake-word was detected, False otherwise
        """
        if not self._enabled or not self._ww_scanning or self._classifier is None:
            return False

        # Update buffer
        self._update_buffer(audio_frame)

        # Check for wake-word every slide_interval samples
        # Check if we've crossed a slide boundary
        if self._samples_read >= self.slide_interval:
            samples_since_last_check = self._samples_read % self.slide_interval
            # We check when we've accumulated at least slide_interval new samples
            if len(audio_frame) >= samples_since_last_check or self._samples_read >= self.window_size:
                # Only check if we have enough audio (2 seconds)
                if self._samples_read >= self.window_size:
                    score = self._extract_score()

                    if score > self.threshold:
                        print(f"FRIDAY detected! (score: {score:.4f})")
                        if self._detection_callback:
                            try:
                                self._detection_callback("friday")
                            except Exception:
                                pass
                        # Debounce: skip ahead to avoid double detection
                        self._samples_read = 0
                        self._audio_buffer = np.zeros(self.window_size, dtype=np.int16)
                        time.sleep(self.debounce_time)
                        return True

        return False

    # ---- Detection loop ----

    def start_listening(self, callback=None):
        """Begin continuous wake-word detection.

        This method now expects frames to be provided externally
        (from MicrophoneService via process_frame()). It will
        process frames until stopped.

        Args:
            callback: Optional callable(wakeword_name) invoked when
                wake word is detected. If not provided, prints to console.
        """
        self._detection_callback = callback

        if not self.enabled:
            print("Wake-word not available — cannot start listening")
            return

        print("Listening for 'FRIDAY' (custom wake-word model)...")

        # Reset the audio buffer
        self._audio_buffer = np.zeros(self.window_size, dtype=np.int16)
        self._samples_read = 0
        self._ww_scanning = True

        # This method is now a stub - actual frame processing happens
        # via process_frame() called by the pipeline loop
        while self._enabled and self._classifier is not None:
            # Check if scanning is temporarily paused
            if not self._ww_scanning:
                # Small sleep to avoid busy-waiting when paused
                time.sleep(0.1)
                continue

            # In the new architecture, frames come from MicrophoneService
            # via process_frame() - we just wait here
            time.sleep(0.05)

        self._ww_scanning = False

    def listen_once(self) -> str | None:
        """Check for wake-word in a single audio block.

        Returns the detected wake-word name, or None if not detected.
        Note: This now requires frames from MicrophoneService.
        """
        if not self.enabled or self._classifier is None:
            return None

        # This is a legacy method - actual detection is via process_frame()
        return None


def get_friday_model_path() -> str:
    """Resolve the absolute path to the FRIDAY verifier model.

    Returns:
        Absolute path to the model file, or the default relative path if not found.
    """
    verifier_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "training-data",
        "friday_verifier.joblib"
    )

    if os.path.isfile(verifier_path):
        return verifier_path
    return "training-data/friday_verifier.joblib"


def create_friday_wakeword(threshold: float = 0.60) -> WakeWord:
    """Convenience function to create a WakeWord instance with the FRIDAY verifier.

    This looks for the FRIDAY verifier model at the standard location:
    training-data/friday_verifier.joblib

    Args:
        threshold: Base model prediction threshold (default 0.60)

    Returns:
        WakeWord instance configured for FRIDAY detection
    """
    verifier_path = get_friday_model_path()

    return WakeWord(
        model_name=verifier_path,
        threshold=threshold,
    )