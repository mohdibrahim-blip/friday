"""
friday/voice/speaker.py

Piper-based speech synthesis service for FRIDAY.

This module provides a dedicated TTS service using Piper,
an open-source neural text-to-speech engine. The service is
isolated behind a dedicated class so the engine can be replaced
in the future if explicitly requested.

CONFIGURED VOICE (user-selected):
  - Voice: en_GB-jenny_dioco-medium.onnx (Jenny, British English, medium quality)
  - length_scale = 0.90
  - sentence_silence = 0.25
  - noise_scale = 0.667
  - noise_w = 0.8
"""

import os
import threading
import time

import numpy as np
import sounddevice as sd

from friday.voice.text_cleaner import clean_for_voice


class PiperTTSService:
    """Piper-based text-to-speech synthesis.

    Generates speech locally using the Piper TTS engine. All
    processing runs offline — no audio is transmitted externally.

    The service runs speech generation in a background thread so
    it does not block the main conversation pipeline. Generated
    audio is played through the default output device and cleaned
    up after playback completes.

    After installing piper-tts and downloading a voice model,
    initialize like:

        tts = PiperTTSService(model_path="en_GB-jenny_dioco-medium.onnx")

    Then call speak() with any text string.
    """

    # Exact user-specified settings
    DEFAULT_MODEL = "en_GB-jenny_dioco-medium.onnx"
    DEFAULT_LENGTH_SCALE = 0.90
    DEFAULT_SENTENCE_SILENCE = 0.25
    DEFAULT_NOISE_SCALE = 0.667
    DEFAULT_NOISE_W = 0.8

    def __init__(
        self,
        model_path: str | None = None,
        speaking_rate: float = 1.0,
        length_scale: float = DEFAULT_LENGTH_SCALE,
        sentence_silence: float = DEFAULT_SENTENCE_SILENCE,
        noise_scale: float = DEFAULT_NOISE_SCALE,
        noise_w: float = DEFAULT_NOISE_W,
    ):
        """Initialize the Piper TTS service.

        Args:
            model_path: Full path to a Piper .onnx voice model file.
                If None, the service will look for the default
                en_GB-jenny_dioco-medium.onnx in common locations.
            speaking_rate: Speech speed multiplier. 1.0 = normal.
                Typical range 0.5–2.0. Lower = faster, higher = slower.
            length_scale: Controls speaking speed (inverse of speaking_rate).
                0.90 = slightly faster than default. Default: 0.90
            sentence_silence: Silence between sentences in seconds. Default: 0.25
            noise_scale: Variance of the generator noise. Default: 0.667
            noise_w: Phoneme width scaling. Default: 0.8
        """
        from piper_tts import PiperVoice, SynthesisConfig

        self.model_path = model_path
        self.speaking_rate = speaking_rate
        self.length_scale = length_scale
        self.sentence_silence = sentence_silence
        self.noise_scale = noise_scale
        self.noise_w = noise_w
        self._engine = None
        self._config_class = SynthesisConfig
        self._sample_rate = 22050
        self._is_speaking = False
        self._playback_complete = threading.Event()

        # Attempt to load Piper; if model is missing, engine stays None
        # and speak() will produce an informative error rather than a crash.
        try:
            # Determine model path
            effective_model = model_path

            if effective_model is None:
                # Check common local locations for the user-selected model
                candidates_by_dir = [
                    os.path.dirname(__file__),
                    os.getcwd(),
                    os.path.join(os.path.expanduser("~"), "piper_models"),
                    ".",
                ]
                for cand_dir in candidates_by_dir:
                    cand = os.path.join(cand_dir, self.DEFAULT_MODEL)
                    if os.path.isfile(cand):
                        effective_model = cand
                        break

            if effective_model and os.path.isfile(effective_model):
                # Load the model using the static load method
                self._engine = PiperVoice.load(effective_model, config_path=None)
                self._sample_rate = self._engine.config.sample_rate

                # Report on SynthesisConfig capabilities
                print(f"Piper voice loaded from: {effective_model}")
                print(f"  Sample rate: {self._sample_rate}")
                print(f"  SynthesisConfig fields: length_scale, noise_scale, noise_w_scale, sentence_silence")
                print(f"  Settings: length_scale={self.length_scale}, "
                      f"sentence_silence={self.sentence_silence}, "
                      f"noise_scale={self.noise_scale}, noise_w={self.noise_w}")

                # Verify SynthesisConfig accepts our fields by testing
                try:
                    test_config = self._config_class(
                        length_scale=self.length_scale,
                        noise_scale=self.noise_scale,
                        noise_w_scale=self.noise_w,
                        sentence_silence=self.sentence_silence,
                    )
                    print("  SynthesisConfig: All fields accepted ✓")
                except Exception as e:
                    print(f"  SynthesisConfig: ERROR - {e}")
            else:
                print(
                    f"Piper model not found — TTS will be unavailable "
                    f"until {self.DEFAULT_MODEL} is available and model_path is set."
                )
                if effective_model:
                    print(f"  Tried path: {effective_model} — not found")
        except ImportError as e:
            print(
                "piper-tts package not installed — TTS service "
                "will be unavailable until piper-tts is installed."
            )
            self._engine = None
        except Exception as e:
            print(f"Failed to initialize Piper TTS: {e}")
            self._engine = None

    def is_available(self) -> bool:
        """Return True if Piper is loaded and ready to synthesize."""
        return self._engine is not None

    def speak(self, text: str, blocking: bool = False):
        """Synthesize and play the given text.

        Args:
            text: The text to speak. Empty or whitespace-only text
                is ignored without error.
            blocking: If True, wait for audio to complete before returning.
                Default False (non-blocking).
        Returns:
            threading.Event: Event that is set when playback completes.
                Caller can wait on this event for precise timing.
        """
        if not text or not text.strip():
            print("Empty text — not synthesizing speech")
            return

        # Clean text for voice output (strip markdown, emoji, etc.)
        text = clean_for_voice(text)

        if not text or not text.strip():
            print("Empty text after cleaning — not synthesizing speech")
            return

        if self._engine is None:
            print("Piper engine not available — cannot synthesize speech")
            # Still announce via console as fallback
            print(f"[TTS would say: {text}]")
            return

        # Mark that we're speaking — this is the key mechanism for
        # preventing the pipeline from transcribing our own output.
        self._is_speaking = True
        # Clear and return the playback completion event
        self._playback_complete.clear()

        try:
            # Run synthesis + playback in a background thread
            # so the main pipeline isn't blocked (unless blocking=True).
            def _synthesize_and_play():
                try:
                    # Create synthesis config with user-specified parameters
                    config = self._config_class(
                        length_scale=self.length_scale,
                        noise_scale=self.noise_scale,
                        noise_w_scale=self.noise_w,
                        sentence_silence=self.sentence_silence,
                    )

                    # Generate WAV audio - consumes the generator
                    audio_chunks = list(self._engine.synthesize(text, config))

                    if not audio_chunks:
                        print("Warning: Generated empty audio")
                        return

                    # Concatenate all audio chunks into a single array
                    import numpy as np
                    all_audio = np.concatenate([
                        chunk.audio_int16_array for chunk in audio_chunks
                    ])

                    if len(all_audio) == 0:
                        print("Warning: Generated empty audio array")
                        return

                    # Add trailing silence (~0.3s) to prevent clipping final word
                    trailing_samples = int(0.3 * self._sample_rate)
                    trailing_silence = np.zeros(trailing_samples, dtype=np.int16)
                    all_audio = np.concatenate([all_audio, trailing_silence])

                    # Play through default device using sounddevice
                    # Ensure audio is 2-D (N, 1) to avoid sounddevice deprecation warning
                    if all_audio.ndim == 1:
                        all_audio = all_audio.reshape(-1, 1)
                    sd.play(
                        all_audio,
                        samplerate=self._sample_rate,
                    )

                    # Wait for playback to finish
                    duration = len(all_audio) / self._sample_rate
                    sd.wait()

                except Exception as e:
                    print(f"Piper TTS error during synthesis/playback: {e}")
                    import traceback
                    traceback.print_exc()
                finally:
                    self._is_speaking = False
                    self._playback_complete.set()

            # Start the synthesis+playback thread
            thread = threading.Thread(
                target=_synthesize_and_play,
                daemon=True,
            )
            thread.start()
            if blocking:
                thread.join()  # Wait for audio to complete if blocking

        except Exception as e:
            print(f"Piper speak() outer error: {e}")
            import traceback
            traceback.print_exc()
            self._is_speaking = False
            self._playback_complete.set()

        return self._playback_complete

    def stop(self):
        """Attempt to stop current speech playback.

        Note: Piper does not have a built-in stop-while-playing
        mechanism. This method sets a flag that causes the playback
        thread to exit its loop at the next opportunity.
        """
        self._is_speaking = False
        try:
            sd.stop()
        except Exception:
            pass
        print("TTS stop requested")

    def force_stop(self):
        """Force stop current speech playback immediately.

        This clears the speaking flag and stops any ongoing audio,
        allowing the pipeline to shut down cleanly.
        """
        with threading.Lock():
            self._is_speaking = False
        try:
            sd.stop()
        except Exception:
            pass
        # Unblock any thread waiting on playback completion
        self._playback_complete.set()

    def greet(self):
        """Play the startup greeting if available.

        Uses the exact greeting: "Hello there. I'm all set up, and ready whenever you are."
        This method blocks until the audio is complete.
        """
        greeting = "Hello there. I'm all set up, and ready whenever you are."
        self.speak(greeting, blocking=True)
        print("Played startup greeting")