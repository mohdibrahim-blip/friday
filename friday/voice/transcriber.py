"""
friday/voice/transcriber.py

Safe transcription wrapper that uses Moonshine for local speech-to-text.
"""

from moonshine_voice import ModelArch, get_model_for_language
import pathlib


class SafeTranscriber:
    """Safe wrapper around Moonshine transcription.

    Handles the case where Moonshine models are not yet downloaded
    or the package is not installed.
    """

    def __init__(self, model_arch: ModelArch = ModelArch.TINY_STREAMING):
        """Initialize the transcriber.

        Args:
            model_arch: Moonshine model architecture to use.
                        TINY_STREAMING is fast and has good accuracy for voice.
        """
        from moonshine_voice import Transcriber

        self._model_arch = model_arch
        self._backend = None
        self._model_path = None

        try:
            # Use the built-in download function to get the model
            # get_model_for_language returns (model_path, model_arch) tuple
            result = get_model_for_language('en', model_arch)

            if isinstance(result, tuple):
                self._model_path = pathlib.Path(result[0])
                # Verify the path exists
                if not self._model_path.exists():
                    raise FileNotFoundError(f"Model path does not exist: {self._model_path}")
            else:
                self._model_path = pathlib.Path(result)

            # Try to create the transcriber
            self._backend = Transcriber(
                model_path=self._model_path,
                model_arch=model_arch,
            )
            print(f"Transcriber initialized with model: {self._model_path}")
        except Exception as e:
            print(f"Warning: Could not initialize transcriber: {e}")
            self._backend = None
            self._model_path = None

    def get_model_info(self) -> dict:
        """Return information about the loaded model."""
        if self._model_path:
            return {
                "model_arch": str(self._model_arch),
                "model_path": str(self._model_path),
                "available": self.is_available(),
            }
        return {
            "model_arch": str(self._model_arch),
            "model_path": None,
            "available": False,
        }

    def is_available(self) -> bool:
        """Check if the transcriber is ready for use."""
        return self._backend is not None

    def transcribe(self, wav_path: str) -> str | None:
        """Transcribe a WAV file to text.

        Uses transcribe_without_streaming() (non-streaming API) to avoid
        the real-time sleep and stream lifecycle issues.

        Args:
            wav_path: Path to the WAV file to transcribe.

        Returns:
            Transcribed text, or None on failure.
        """
        if not self.is_available():
            print("Transcriber not available - no transcription")
            return None

        try:
            import wave
            import numpy as np

            # Load the WAV file
            with wave.open(wav_path, 'rb') as wf:
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                audio_bytes = wf.readframes(n_frames)

            # Convert to float32 array [-1, 1]
            audio_data = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0

            # Use non-streaming API - no stream creation, no sleep, no update_transcription loop
            # transcribe_without_streaming(audio_data: List[float], sample_rate: int, flags: int = 0) -> Transcript
            transcript_obj = self._backend.transcribe_without_streaming(
                audio_data=audio_data.tolist(),
                sample_rate=sample_rate,
                flags=0,
            )

            # Extract text from transcript lines
            if hasattr(transcript_obj, 'lines') and transcript_obj.lines:
                texts = []
                for line in transcript_obj.lines:
                    if hasattr(line, 'text') and line.text:
                        texts.append(line.text)
                if texts:
                    return ' '.join(texts)

            return None

        except Exception as e:
            print(f"Transcription failed: {e}")
            import traceback
            traceback.print_exc()
            return None