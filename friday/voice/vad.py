"""
friday/voice/vad.py

Voice Activity Detection for determining speech boundaries.

Uses a simple energy-based approach to detect speech vs silence.
This is a lightweight alternative to webrtcvad that doesn't require
external dependencies beyond numpy.

Now includes speech-onset detection logic:
- Phase 1: Wait for speech onset (max 6s) - only starts silence countdown after 0.2s of speech
- Phase 2: Normal VAD - end after 1.2s continuous silence after speech started
- Phase 3: Hard stop at 15s max duration
"""

import numpy as np


# Named constants for VAD behavior - NOT magic numbers
SPEECH_ONSET_THRESHOLD = 0.01        # Energy threshold for speech detection (same as silence)
SPEECH_ONSET_MIN_DURATION = 0.2      # Seconds of continuous speech before starting silence countdown
SPEECH_ONSET_MAX_WAIT = 6.0          # Maximum seconds to wait for speech to begin
POST_SPEECH_SILENCE_DURATION = 1.2   # Seconds of silence AFTER speech started to end recording
MAX_RECORDING_DURATION = 15.0        # Hard maximum recording duration


class VAD:
    """Simple energy-based Voice Activity Detector with speech-onset logic.

    Detects silence vs speech based on RMS energy levels.
    Implements three-phase recording logic:
    1. Waiting for speech onset (up to SPEECH_ONSET_MAX_WAIT seconds)
    2. Speech active - tracking silence after speech began
    3. Max duration reached - force stop
    """

    def __init__(
        self,
        silence_threshold: float = SPEECH_ONSET_THRESHOLD,
        silence_duration: float = POST_SPEECH_SILENCE_DURATION,
        max_recording_duration: float = MAX_RECORDING_DURATION,
        speech_onset_threshold: float = SPEECH_ONSET_THRESHOLD,
        speech_onset_min_duration: float = SPEECH_ONSET_MIN_DURATION,
        speech_onset_max_wait: float = SPEECH_ONSET_MAX_WAIT,
    ):
        """Initialize the VAD.

        Args:
            silence_threshold: RMS energy threshold for silence detection.
                Lower values = more sensitive. Default from SPEECH_ONSET_THRESHOLD.
            silence_duration: Seconds of silence AFTER speech started to trigger end-of-speech.
                Default from POST_SPEECH_SILENCE_DURATION.
            max_recording_duration: Maximum recording time in seconds.
                Default from MAX_RECORDING_DURATION.
            speech_onset_threshold: Energy threshold for speech onset detection.
                Default from SPEECH_ONSET_THRESHOLD.
            speech_onset_min_duration: Seconds of continuous speech before starting silence countdown.
                Default from SPEECH_ONSET_MIN_DURATION.
            speech_onset_max_wait: Maximum seconds to wait for speech to begin.
                Default from SPEECH_ONSET_MAX_WAIT.
        """
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.max_recording_duration = max_recording_duration
        self.speech_onset_threshold = speech_onset_threshold
        self.speech_onset_min_duration = speech_onset_min_duration
        self.speech_onset_max_wait = speech_onset_max_wait

        # Internal state for speech-onset detection
        self._speech_started = False
        self._speech_onset_frames = 0
        self._frame_duration = 0.05  # Will be set by caller

    def is_silent(self, audio_chunk: np.ndarray) -> bool:
        """Check if an audio chunk is silent.

        Args:
            audio_chunk: numpy array of audio samples (int16)

        Returns:
            True if the chunk is below the silence threshold
        """
        if audio_chunk is None or len(audio_chunk) == 0:
            return True

        # Convert to float and compute RMS
        audio_float = audio_chunk.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(audio_float ** 2))

        return rms < self.silence_threshold

    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        """Check if an audio chunk contains speech (above threshold).

        Args:
            audio_chunk: numpy array of audio samples (int16)

        Returns:
            True if the chunk is above the speech onset threshold
        """
        if audio_chunk is None or len(audio_chunk) == 0:
            return False

        # Convert to float and compute RMS
        audio_float = audio_chunk.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(audio_float ** 2))

        return rms >= self.speech_onset_threshold

    def process_frame(self, audio_chunk: np.ndarray, frame_duration: float) -> dict:
        """Process a single audio frame and return VAD state.

        This implements the three-phase logic:
        1. Waiting for speech onset
        2. Speech active - tracking silence
        3. Max duration

        Args:
            audio_chunk: Audio frame (int16, flattened)
            frame_duration: Duration of this frame in seconds

        Returns:
            dict with keys:
                - 'should_stop': True if recording should end
                - 'speech_started': True if speech has been detected
                - 'elapsed': Total elapsed time
                - 'silence_time': Current silence duration (if speech started)
                - 'onset_wait_time': Time waiting for speech onset
                - 'reason': String explaining the decision
        """
        self._frame_duration = frame_duration
        is_silent = self.is_silent(audio_chunk)
        is_speech = self.is_speech(audio_chunk)

        result = {
            'should_stop': False,
            'speech_started': self._speech_started,
            'elapsed': 0.0,
            'silence_time': 0.0,
            'onset_wait_time': 0.0,
            'reason': '',
        }

        # This will be called with elapsed time from caller
        # We just process the frame logic here

        if not self._speech_started:
            # Phase 1: Waiting for speech onset
            if is_speech:
                self._speech_onset_frames += 1
                onset_time = self._speech_onset_frames * frame_duration

                if onset_time >= self.speech_onset_min_duration:
                    # Speech has been sustained long enough - transition to Phase 2
                    self._speech_started = True
                    self._speech_onset_frames = 0
                    result['speech_started'] = True
                    result['reason'] = f"Speech onset detected after {onset_time:.2f}s"
                else:
                    result['reason'] = f"Building speech onset: {onset_time:.2f}s/{self.speech_onset_min_duration}s"
            else:
                # Reset onset counter on silence
                self._speech_onset_frames = 0
                result['reason'] = "Waiting for speech onset..."

            result['onset_wait_time'] = self._speech_onset_frames * frame_duration
        else:
            # Phase 2: Speech has started - track silence
            if is_silent:
                self._speech_onset_frames += 1  # Reusing counter for silence frames
                silence_time = self._speech_onset_frames * frame_duration
                result['silence_time'] = silence_time
                result['reason'] = f"Silence: {silence_time:.2f}s/{self.silence_duration}s"

                if silence_time >= self.silence_duration:
                    result['should_stop'] = True
                    result['reason'] = f"End of speech detected after {silence_time:.2f}s silence"
            else:
                # Speech continues - reset silence counter
                self._speech_onset_frames = 0
                result['silence_time'] = 0.0
                result['reason'] = "Speech active"

        return result

    def should_max_duration(self, current_time: float) -> bool:
        """Check if recording has exceeded maximum duration.

        Args:
            current_time: Elapsed recording time in seconds

        Returns:
            True if recording should stop due to max duration
        """
        return current_time >= self.max_recording_duration

    def should_end_speech(self, silence_frames: int, frame_duration: float) -> bool:
        """Check if we should end speech recording based on silence (legacy API).

        Args:
            silence_frames: Number of consecutive silence frames
            frame_duration: Duration of each frame in seconds

        Returns:
            True if silence has persisted long enough to end speech
        """
        total_silence_time = silence_frames * frame_duration
        return total_silence_time >= self.silence_duration

    def reset(self):
        """Reset VAD state for a new recording."""
        self._speech_started = False
        self._speech_onset_frames = 0