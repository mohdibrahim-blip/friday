"""
friday/voice/listener.py

Complete voice pipeline orchestrator — ties together microphone,
wake-word, VAD, recorder, transcriber, and speaker into a single
end-to-end flow.

The listener manages the complete voice lifecycle:
  1. User enables voice (microphone + wake-word start)
  2. Wake-word detection runs until activation
  3. VAD monitors recording boundaries with speech-onset detection
  4. Recorder captures the utterance via MicrophoneService frames
  5. Moonshine transcribes
  6. Friday.ask() generates response
  7. Piper synthesizes response
  8. Returns to wake-word listening or conversation mode

Key design decisions:
  - MicrophoneService is the SINGLE OWNER of the audio input stream
  - Wake-word pauses during recording and TTS playback
  - Mic gating during playback prevents self-transcription
  - Speech-onset VAD: wait for speech before silence countdown
  - Uncertain speech handling: max 2 retries, then quiet wait
  - Spoken "Yes?" acknowledgment after wake-word
  - Clean shutdown without PaErrorCode -9983
  - Speaker trailing silence (~0.3s) prevents clipped endings
  - Debug WAV saving (max 10 files) for failed recordings
"""

import os
import time
import threading
import queue
import tempfile
import wave

import numpy as np
import sounddevice as sd

from friday.voice.wakeword import WakeWord
from friday.voice.recorder import MicrophoneService
from friday.voice.vad import VAD, SPEECH_ONSET_THRESHOLD, SPEECH_ONSET_MIN_DURATION, SPEECH_ONSET_MAX_WAIT, POST_SPEECH_SILENCE_DURATION, MAX_RECORDING_DURATION
from friday.voice.transcriber import SafeTranscriber
from friday.voice.speaker import PiperTTSService


class VoicePipeline:
    """Complete voice pipeline orchestrator.

    Coordinates the full voice assistant flow from wake-word detection
    through to spoken response, with proper enable/disable lifecycle
    and echo prevention.

    The pipeline is designed around these principles:
      - MicrophoneService is the single owner of the audio input stream
      - Wake-word pauses during recording and TTS playback
      - Mic gating prevents assistant from hearing itself
      - VAD with speech-onset logic provides auto-stop boundaries
      - _pipeline_speaking flag prevents echo/self-transcription
      - Every component can be queried for availability before use
      - Failures in one component do not crash the entire pipeline
    """

    # Pipeline states for status reporting
    STATE_DISABLED = "disabled"
    STATE_LISTENING = "listening_for_wake_word"
    STATE_LISTENING_CONVERSATION = "listening_for_next_question"
    STATE_WAKE_DETECTED = "wake_word_detected"
    STATE_ACKNOWLEDGING = "acknowledging"
    STATE_RECORDING = "recording"
    STATE_PROCESSING = "processing"
    STATE_SPEAKING = "speaking"
    STATE_ERROR = "error"

    def __init__(
        self,
        *,
        wake_word_model: str | None = None,
        wake_word_threshold: float = 0.60,
        vad_silence_threshold: float = SPEECH_ONSET_THRESHOLD,
        vad_silence_duration: float = POST_SPEECH_SILENCE_DURATION,
        vad_max_duration: float = MAX_RECORDING_DURATION,
        tts_voice_model: str | None = None,
        tts_speaking_rate: float = 1.0,
        greeting_on_start: bool = True,
    ):
        """
        Initialize the complete voice pipeline.

        Args:
            wake_word_model: Path to a wake-word model file (.joblib for FRIDAY).
                If None, defaults to training-data/friday_verifier.joblib.
            wake_word_threshold: Detection score threshold 0.0-1.0.
            vad_silence_threshold: RMS energy threshold for silence.
            vad_silence_duration: Seconds of silence AFTER speech started to trigger end-of-speech.
            vad_max_duration: Max seconds to record regardless of voice.
            tts_voice_model: Path to Piper .onnx model, or None for default lookup.
            tts_speaking_rate: Speaking speed multiplier (0.5-2.0).
            greeting_on_start: If True, play startup greeting when enabled.
        """

        # ---- Core services ----
        self.mic_service = MicrophoneService(
            sample_rate=16000,
            channels=1,
            blocksize=800,  # 50ms at 16kHz
        )

        # Determine wake word model path (resolve to absolute path)
        if wake_word_model is None:
            from friday.voice.wakeword import get_friday_model_path
            final_wake_model = get_friday_model_path()
            greet_on_init = False  # Greeting will be played after full init
        else:
            final_wake_model = wake_word_model
            greet_on_init = False

        self.wake_word = WakeWord(
            model_name=final_wake_model,
            threshold=wake_word_threshold,
            greeting_on_start=greet_on_init,
        )

        self.vad = VAD(
            silence_threshold=vad_silence_threshold,
            silence_duration=vad_silence_duration,
            max_recording_duration=vad_max_duration,
        )

        self.transcriber = SafeTranscriber()

        self.speaker = PiperTTSService(
            model_path=tts_voice_model,
            speaking_rate=tts_speaking_rate,
        )

        self._greeting_on_start = greeting_on_start
        self._greeting_played = False

        # ---- Pipeline state ----
        self._pipeline_state = self.STATE_DISABLED
        self._pipeline_lock = threading.Lock()
        self._enable_lock = threading.Lock()  # prevents re-entrant enable
        self._ww_thread = None  # Track wake-word thread
        self._pipeline_thread = None

        # Conversation mode: after first wake-word, stay in conversation
        # without requiring "FRIDAY" again
        self._conversation_mode = False
        self._conversation_timeout = 30.0  # seconds of inactivity before returning to wake-word mode
        self._last_interaction_time = 0

        # Wake-word event queue for communication between WW thread and pipeline
        self._wake_word_queue = queue.Queue()

        # ---- Uncertain speech handling ----
        self._consecutive_failures = 0
        self._max_consecutive_failures = 2

        # ---- Callback hooks ----
        self.on_wake_word_detected = None  # called(wakeword_name)
        self.on_state_changed = None     # called(new_state)

        # ---- Integration flag: Piper's _is_speaking sync ----
        # The speaker service maintains its own _is_speaking flag.
        # This mirror ensures the pipeline can check "is the assistant
        # currently speaking?" without race conditions.
        self._pipeline_speaking = False
        self._speaking_lock = threading.Lock()

        # ---- Mode tracking for tests/debug ----
        self._mode_history = []  # List of (timestamp, state, mic_mode, ww_paused)

        print("VoicePipeline initialized")
        self._report_state(self.STATE_DISABLED)

    # ---- Enable / Disable ----

    @property
    def enabled(self) -> bool:
        """Is the full voice pipeline active?"""
        return self.mic_service.enabled and self.wake_word.enabled

    def enable_voice(self):
        """Explicitly enable the voice pipeline.

        This starts the microphone and wake-word detection.
        Voice input is now active. Text-only Friday.ask() still works
        independently — this only adds the voice pathway.
        """
        with self._enable_lock:
            if self._pipeline_state != self.STATE_DISABLED:
                print(f"Voice already in state: {self._pipeline_state}")
                return

            print("=== Enabling voice pipeline ===")

            # 1. Enable microphone (starts the callback-based InputStream)
            try:
                self.mic_service.enable()
            except Exception as e:
                print(f"Failed to enable microphone: {e}")
                self._report_state(self.STATE_ERROR)
                return

            # 2. Enable wake-word detection
            if self.wake_word.model is None:
                print("ERROR: Wake-word model could not be loaded!")
                print("  Train the FRIDAY wake-word model with: python train_friday.py")
                print("  Then run: python record_friday.py to record samples")
                self.mic_service.disable()
                self._report_state(self.STATE_ERROR)
                return
            try:
                self.wake_word.enable()
            except Exception as e:
                print(f"Failed to enable wake-word: {e}")
                self.mic_service.disable()
                self._report_state(self.STATE_ERROR)
                return

            # 3. Play startup greeting if enabled (and TTS is available)
            if self._greeting_on_start and not self._greeting_played:
                if self.speaker.is_available():
                    print("Playing startup greeting...")
                    # Play greeting BLOCKING before starting wake-word detection
                    self._play_greeting()
                else:
                    print("Speaker not available - greeting will be skipped")

            # 4. Set state to LISTENING BEFORE starting threads
            # (so _enabled property returns True for wake-word thread)
            self._pipeline_state = self.STATE_LISTENING
            self._report_state(self.STATE_LISTENING)

            # 5. Start wake-word detection thread (persistent background)
            # Only start AFTER greeting finishes to avoid false detection
            self._start_wake_word_thread()

            # 6. Start pipeline listening loop
            self._pipeline_thread = threading.Thread(
                target=self._pipeline_loop,
                daemon=True,
            )
            self._pipeline_thread.start()

    def _play_greeting(self):
        """Play the startup greeting if speaker is available."""
        if self.speaker.is_available():
            self.speaker.greet()
            self._greeting_played = True
        else:
            print("Speaker not available - greeting skipped")

    def _start_wake_word_thread(self):
        """Start the persistent wake-word detection thread."""
        if self._ww_thread is not None and self._ww_thread.is_alive():
            return

        self._ww_thread = threading.Thread(
            target=self._wake_word_worker,
            daemon=True,
        )
        self._ww_thread.start()

    def _wake_word_worker(self):
        """Background worker that runs wake-word detection persistently.

        Frames come from MicrophoneService via get_wakeword_frame().
        """
        self.mic_service.set_mode("wakeword")

        # Resume wake-word detection (sets _ww_scanning = True and resets buffer)
        self.wake_word.resume()

        while self._enabled and self.wake_word.enabled:
            # Check if scanning is temporarily paused
            if not self.wake_word._ww_scanning:
                # Small sleep to avoid busy-waiting when paused
                time.sleep(0.1)
                continue

            # Get frame from microphone service
            frame = self.mic_service.get_wakeword_frame(timeout=0.1)
            if frame is not None:
                detected = self.wake_word.process_frame(frame)
                if detected:
                    # Wake-word detected - signal the pipeline
                    self._wake_word_queue.put("friday")

            # Small sleep to prevent CPU spinning
            time.sleep(0.01)

        self.mic_service.set_mode("none")

    def _on_wake_word_detected(self, wakeword_name):
        """Callback when wake-word is detected - puts event on queue."""
        # Only process if not in conversation mode
        if not self._conversation_mode:
            self._wake_word_queue.put(wakeword_name)

    def _wait_for_wake_word(self, timeout: float = 120.0) -> str | None:
        """Wait for wake-word detection event from background thread."""
        try:
            result = self._wake_word_queue.get(timeout=timeout)
            # None is a sentinel value meaning shutdown
            if result is None:
                return None
            return result
        except queue.Empty:
            return None

    def disable_voice(self):
        """Explicitly disable the voice pipeline.

        This stops microphone capture, halts wake-word detection,
        and ensures no ongoing recording or synthesis continues.
        Changing a UI label is not sufficient — this actually stops
        audio capture and releases the device.
        """
        print("=== Disabling voice pipeline ===")

        # Check if we're already in the process of disabling
        if self._pipeline_state == self.STATE_DISABLED:
            print("Voice pipeline already disabled")
            return

        # First, signal all threads to stop (without holding enable_lock)
        # Set state to disabled FIRST so threads check it
        self._pipeline_state = self.STATE_DISABLED
        _report_state_captured = self._report_state
        _is_calling_from_pipeline = threading.current_thread() is self._pipeline_thread

        # 1. Disable wake-word (stops its processing)
        self.wake_word.disable()

        # 2. Disable microphone (stops capture, releases device)
        self.mic_service.disable()

        # 3. Ensure speaker stops if currently speaking
        self.speaker.stop()

        # 4. Reset pipeline speaking flag
        with self._speaking_lock:
            self._pipeline_speaking = False

        # 5. Wake up any blocking queue operations
        try:
            self._wake_word_queue.put_nowait(None)  # Sentinel to unblock pipeline thread
        except Exception:
            pass

        # 6. Interrupt any blocking TTS/speaker operation and unblock playback wait
        self.speaker.force_stop()  # This calls sd.stop() AND sets _playback_complete.set()

        # 7. Wait for pipeline thread to finish (with timeout)
        # BUT: if we're already inside the pipeline thread, skip join (would deadlock)
        if not _is_calling_from_pipeline:
            if self._pipeline_thread is not None:
                try:
                    self._pipeline_thread.join(timeout=5.0)
                except Exception:
                    pass
                # If still alive, try again with longer timeout
                if self._pipeline_thread is not None and self._pipeline_thread.is_alive():
                    try:
                        self._pipeline_thread.join(timeout=5.0)
                    except Exception:
                        pass

        if self._ww_thread is not None:
            try:
                self._ww_thread.join(timeout=3.0)
            except Exception:
                pass

        _report_state_captured(self.STATE_DISABLED)
        print("Voice pipeline disabled — microphone capture stopped")

    @property
    def _enabled(self) -> bool:
        """Check if pipeline is enabled (for wake-word worker)."""
        return self._pipeline_state != self.STATE_DISABLED

    def run(self, greeting: bool = True):
        """Run the voice pipeline (blocking entry point for interactive testing).

        This enables voice, plays the startup greeting (if greeting=True),
        and enters a waiting loop until Ctrl+C is pressed.

        Args:
            greeting: If True (default), play the startup greeting.
        """
        if greeting:
            # Play greeting first (blocking) if not already played
            if not self._greeting_played and self.speaker.is_available():
                print("Playing startup greeting...")
                self.speaker.greet()
                self._greeting_played = True

        self.enable_voice()

        print()
        print("FRIDAY is listening. Say 'FRIDAY' to activate.")
        print("Say 'go to sleep' to return to wake-word mode.")
        print("Press Ctrl+C to exit.")

        # Keep main thread alive until Ctrl+C
        try:
            import time
            while self._pipeline_state != self.STATE_DISABLED:
                time.sleep(1)
                status = self.get_status()
                print(f"  Status: {status['state']} | mic={status['microphone_enabled']} | "
                      f"ww={status['wake_word_enabled']} | TTS={status['tts_available']} | "
                      f"STT={status['stt_available']} | conv={status['conversation_mode']}")
        except KeyboardInterrupt:
            print("\nInterrupt received...")
            self.disable_voice()

        print("FRIDAY stopped.")

    # ---- Pipeline main loop ----

    def _pipeline_loop(self):
        """Main orchestration loop: listen → wake-word → record → transcribe → respond."""

        # Track if we've ever detected the wake word (for conversation mode)
        wake_word_ever_detected = False

        try:
            while True:
                # Check if we should continue
                with self._enable_lock:
                    if self._pipeline_state == self.STATE_DISABLED:
                        break

                # Check conversation mode timeout
                if self._conversation_mode:
                    import time
                    if time.time() - self._last_interaction_time > self._conversation_timeout:
                        print(f"Conversation timeout ({self._conversation_timeout}s) - returning to wake-word mode")
                        self._conversation_mode = False
                        self._consecutive_failures = 0
                        # Return to standby: wake-word mode with WW resumed
                        self._set_mode("wakeword", False)
                        self._report_state(self.STATE_LISTENING)
                        continue  # Restart loop in standby mode

                # Two different entry paths:
                # 1. Standby (not in conversation): wait for wake-word -> "Yes?" -> record
                # 2. Conversation mode: skip wake-word, go directly to recording
                if not self._conversation_mode:
                    # === STANDBY PATH ===
                    self._report_state(self.STATE_LISTENING)
                    # Standby: mic in wakeword mode, WW not paused
                    self._set_mode("wakeword", False)
                    detected = self._wait_for_wake_word()

                    if detected is None:
                        # Wake-word thread ended unexpectedly
                        break

                    wake_word_ever_detected = True
                    self._conversation_mode = True
                    import time
                    self._last_interaction_time = time.time()

                    # Step 2: Wake-word detected — pause wake-word, speak "Yes?"
                    self._report_state(self.STATE_WAKE_DETECTED)

                    # Pause wake-word detection to prevent re-triggering
                    # WW paused, mic in none mode (will switch to recording after "Yes?")
                    self._set_mode("none", True)

                    # Speak acknowledgment
                    self._report_state(self.STATE_ACKNOWLEDGING)
                    if self.speaker.is_available():
                        self.speaker.speak("Yes?", blocking=True)
                    else:
                        print("[Yes?]")

                    # Now fall through to recording
                else:
                    # === CONVERSATION MODE PATH ===
                    # Skip wake-word, go directly to recording
                    # Small delay to let user start speaking
                    import time
                    time.sleep(0.2)
                    # State will be set to recording below

                # Step 3: Record utterance (VAD-governed with speech-onset logic)
                self._report_state(self.STATE_RECORDING)
                self._set_mode("recording", True)
                record_start = time.time()
                wav_path = self._record_utterance()
                record_duration = time.time() - record_start
                # After recording, mic to none, WW still paused during processing
                self._set_mode("none", True)

                if wav_path is None:
                    # Recording failed or was cancelled
                    if not self._conversation_mode:
                        self._set_mode("wakeword", False)
                        continue
                    # In conversation mode, just retry
                    self._set_mode("none", True)
                    continue

                # Step 4: Transcribe
                self._report_state(self.STATE_PROCESSING)
                transcribe_start = time.time()
                text = self.transcriber.transcribe(wav_path)
                transcribe_duration = time.time() - transcribe_start

                # Save debug recording if transcription failed
                if text is None or not text.strip():
                    self._handle_uncertain_speech(wav_path)
                    # WAV will be cleaned up in _handle_uncertain_speech
                    self._set_mode("none", True)
                    continue

                # Clear the temp WAV file immediately after transcription
                try:
                    import os
                    if os.path.exists(wav_path):
                        os.unlink(wav_path)
                except Exception:
                    pass

                # Reset consecutive failures on successful transcription
                self._consecutive_failures = 0

                # Update interaction time
                self._last_interaction_time = time.time()

                # Step 5: Check for stop phrases BEFORE Friday.ask()
                # Normalize transcript for stop phrase matching
                normalized_text = text.lower().strip()
                # Remove trailing punctuation
                import string
                normalized_text = normalized_text.rstrip(string.punctuation)

                stop_phrases = {
                    "go to sleep", "goes to sleep", "go back to sleep",
                    "stop listening", "that's all", "goodnight",
                }

                if normalized_text in stop_phrases:
                    print(f"Stop phrase detected: '{text}' - returning to wake-word mode")
                    # Speak a brief goodbye
                    if self.speaker.is_available():
                        self.speaker.speak("Goodbye, sir.", blocking=True)
                    # Return to standby mode
                    self._conversation_mode = False
                    self._consecutive_failures = 0
                    self._set_mode("wakeword", False)
                    self._report_state(self.STATE_LISTENING)
                    continue

                # Step 5b: Check for control phrases BEFORE Friday.ask()
                # "cancel that" - cancel current task/plan
                # "what's the status" / "what is the status" - get task status
                control_phrases = {
                    "cancel that": "cancel",
                    "cancel": "cancel",
                    "stop that": "cancel",
                    "what's the status": "status",
                    "what is the status": "status",
                    "status": "status",
                }

                # Check exact match or starts with for control phrases
                control_action = None
                for phrase, action in control_phrases.items():
                    if normalized_text == phrase or normalized_text.startswith(phrase + " "):
                        control_action = action
                        break

                if control_action:
                    from friday.core.friday import Friday
                    friday = Friday()
                    if control_action == "cancel":
                        # Cancel any running task in TaskManager
                        friday.task_manager.cancel_all()
                        answer = "Task cancelled, sir."
                        print("Control phrase: cancel task")
                    elif control_action == "status":
                        # Get task status from TaskManager
                        stats = friday.task_manager.get_stats()
                        if stats["running"]:
                            current = stats["running"][0]
                            answer = f"Currently running: {current['skill']} {current['action']} ({current['progress']})"
                        elif stats["queued"] > 0:
                            answer = f"{stats['queued']} tasks queued, sir."
                        elif stats["completed"] > 0 or stats["failed"] > 0:
                            answer = f"Last session: {stats['completed']} completed, {stats['failed']} failed."
                        else:
                            answer = "No active tasks, sir."
                        print(f"Control phrase: status - {answer}")

                    # Speak the response and continue to next iteration
                    if answer and isinstance(answer, str) and answer.strip():
                        synth_start = time.time()
                        self._report_state(self.STATE_SPEAKING)
                        self._pipeline_speaking = True
                        self._set_mode("none", True)
                        playback_complete = self.speaker.speak(answer.strip())

                        word_count = len(answer.strip().split())
                        estimated_audio_duration = max(word_count / 2.5, 1.0)
                        timeout = min(estimated_audio_duration + 2.0, 30.0)

                        playback_finished = playback_complete.wait(timeout=timeout)
                        synth_duration = time.time() - synth_start

                        if not playback_finished:
                            print(f"WARNING: TTS playback timeout after {timeout:.1f}s")
                        self._pipeline_speaking = False

                        # Log timing
                        transcript_log = text[:80].replace('\n', ' ') if text else ""
                        answer_log = answer[:80].replace('\n', ' ') if answer else ""
                        print(
                            f"[TIMING] record={record_duration:.2f}s "
                            f"transcribe={transcribe_duration:.2f}s "
                            f"ask=0.00s "
                            f"synth={synth_duration:.2f}s "
                            f"e2e_to_first_audio={transcribe_duration:.2f}s "
                            f"transcript='{transcript_log}' answer='{answer_log}'"
                        )

                    # Clear queues and continue to next loop iteration
                    self.mic_service._clear_queues()
                    time.sleep(0.3)
                    continue

                # Step 6: Pass to Friday.ask() — but FIRST check
                # that the assistant is NOT currently speaking Piper.
                # If it IS speaking, ignore this transcription to avoid
                # echo/self-captioning.
                with self._speaking_lock:
                    is_assistant_speaking = self._pipeline_speaking

                if is_assistant_speaking:
                    print(
                        "Assistant currently speaking — ignoring "
                        "transcription to avoid echo."
                    )
                    # Wait for speaker to finish, then retry
                    time.sleep(0.5)
                    self._set_mode("none", True)
                    continue

                # Check for shutdown before processing
                if self._pipeline_state == self.STATE_DISABLED:
                    break

                # Step 7: Generate response via Friday.ask()
                self._report_state(self.STATE_PROCESSING)
                ask_start = time.time()
                try:
                    from friday.core.friday import Friday

                    friday = Friday()
                    answer = friday.ask(text, voice_mode=True)
                except TypeError:
                    # Backward compatibility if Friday.ask() doesn't accept voice_mode
                    from friday.core.friday import Friday
                    friday = Friday()
                    answer = friday.ask(text)
                except Exception as e:
                    # Crash guard: catch any exception from Friday.ask(), log it,
                    # speak error message, and keep pipeline alive
                    ask_duration = time.time() - ask_start
                    import traceback
                    print(f"ERROR in Friday.ask(): {e}")
                    traceback.print_exc()
                    if self.speaker.is_available():
                        self.speaker.speak("Sorry, I couldn't do that.", blocking=True)
                    # Log timing and continue pipeline
                    transcript_log = text[:80].replace('\n', ' ') if text else ""
                    print(
                        f"[TIMING] record={record_duration:.2f}s "
                        f"transcribe={transcribe_duration:.2f}s "
                        f"ask={ask_duration:.2f}s "
                        f"synth=0.00s "
                        f"e2e_to_first_audio={transcribe_duration + ask_duration:.2f}s "
                        f"transcript='{transcript_log}' answer='ERROR'"
                    )
                    # After error, clear queues and continue
                    self.mic_service._clear_queues()
                    self._pipeline_speaking = False
                    if self._conversation_mode:
                        self._set_mode("recording", True)
                        self._report_state(self.STATE_LISTENING_CONVERSATION)
                    else:
                        self._set_mode("wakeword", False)
                        self._report_state(self.STATE_LISTENING)
                    time.sleep(0.3)
                    continue
                ask_duration = time.time() - ask_start

                # Check for shutdown after Friday.ask()
                if self._pipeline_state == self.STATE_DISABLED:
                    break

                # Step 8: Speak the response via Piper
                synth_start = time.time()
                try:
                    if answer and isinstance(answer, str) and answer.strip():
                        self._report_state(self.STATE_SPEAKING)
                        self._pipeline_speaking = True
                        # During speaking: mic none, WW paused
                        self._set_mode("none", True)
                        # Get playback completion event from speaker
                        playback_complete = self.speaker.speak(answer.strip())

                        # Wait for playback to complete using the event
                        # Estimate audio duration for timeout with safety margin
                        # Rough estimate: ~150 words per minute = ~2.5 words/sec
                        # Add 2 seconds safety margin
                        word_count = len(answer.strip().split())
                        estimated_audio_duration = max(word_count / 2.5, 1.0)
                        timeout = estimated_audio_duration + 2.0
                        # Cap timeout at reasonable maximum
                        timeout = min(timeout, 30.0)

                        playback_finished = playback_complete.wait(timeout=timeout)
                        synth_duration = time.time() - synth_start

                        if not playback_finished:
                            print(f"WARNING: TTS playback timeout after {timeout:.1f}s (estimated audio: {estimated_audio_duration:.1f}s)")
                        else:
                            print(f"Playback completed in {synth_duration:.2f}s")

                        self._pipeline_speaking = False

                        # Per-stage timing log
                        # record_duration = recording time (from VAD speech onset to end)
                        # transcribe_duration = Moonshine processing time
                        # ask_duration = Qwen3/Ollama processing time
                        # synth_duration = Piper synthesis + playback time
                        # time_to_first_audio = from end of speech to start of TTS playback
                        time_to_first_audio = transcribe_duration + ask_duration
                        # Log transcript and answer (truncated to 80 chars each)
                        transcript_log = text[:80].replace('\n', ' ') if text else ""
                        answer_log = answer[:80].replace('\n', ' ') if answer else ""
                        print(
                            f"[TIMING] record={record_duration:.2f}s "
                            f"transcribe={transcribe_duration:.2f}s "
                            f"ask={ask_duration:.2f}s "
                            f"synth={synth_duration:.2f}s "
                            f"e2e_to_first_audio={time_to_first_audio:.2f}s "
                            f"transcript='{transcript_log}' answer='{answer_log}'"
                        )
                    else:
                        print("No valid response from Friday.ask()")
                        synth_duration = 0.0
                        self._pipeline_speaking = False
                except Exception as e:
                    print(f"Error in Friday.ask() pipeline: {e}")
                    synth_duration = 0.0
                    ask_duration = time.time() - ask_start
                    transcript_log = text[:80].replace('\n', ' ') if text else ""
                    print(
                        f"[TIMING] record={record_duration:.2f}s "
                        f"transcribe={transcribe_duration:.2f}s "
                        f"ask={ask_duration:.2f}s "
                        f"synth=0.00s "
                        f"e2e_to_first_audio={transcribe_duration + ask_duration:.2f}s "
                        f"transcript='{transcript_log}' answer='ERROR'"
                    )
                    self._pipeline_speaking = False

                # After speaking, discard any stale frames before re-entering recording/listening
                self.mic_service._clear_queues()

                # Step 8: Return to appropriate listening state
                if self._conversation_mode:
                    # Listening for next question: mic in recording mode, WW paused
                    self._set_mode("recording", True)
                    self._report_state(self.STATE_LISTENING_CONVERSATION)  # "Listening for next question"
                else:
                    # Return to standby: mic in wakeword mode, WW resumed
                    self._set_mode("wakeword", False)
                    self._report_state(self.STATE_LISTENING)

                # Small cooldown before the loop restarts
                time.sleep(0.3)

        except Exception as e:
            print(f"Pipeline loop fatal error: {e}")
            import traceback
            traceback.print_exc()
            self._report_state(self.STATE_ERROR)
        finally:
            # Ensure cleanup on exit
            self.disable_voice()

    # ---- Record utterance with speech-onset VAD ----

    def _record_utterance(self) -> str | None:
        """Record user speech using speech-onset VAD logic.

        Phases:
        1. Waiting for speech onset (up to SPEECH_ONSET_MAX_WAIT seconds)
           - Only starts silence countdown after speech sustained for SPEECH_ONSET_MIN_DURATION
        2. Speech active - tracking silence (POST_SPEECH_SILENCE_DURATION)
        3. Max duration reached (MAX_RECORDING_DURATION)

        Returns:
            Path to recorded WAV file, or None if recording failed.
        """
        recorded_frames = []
        recording_start_time = time.time()
        frame_duration = self.mic_service.blocksize / self.mic_service.sample_rate  # 0.05s

        # VAD state
        speech_started = False
        speech_onset_frames = 0
        silence_frames = 0

        print("Listening for speech...")

        while True:
            # Check if pipeline is still enabled
            if self._pipeline_state == self.STATE_DISABLED:
                return None

            # Get frame from microphone service
            frame = self.mic_service.get_recording_frame(timeout=0.1)
            if frame is None:
                continue

            recorded_frames.append(frame)

            # Check VAD
            is_silent = self.vad.is_silent(frame)
            is_speech = self.vad.is_speech(frame)

            elapsed = time.time() - recording_start_time

            if not speech_started:
                # Phase 1: Waiting for speech onset
                if is_speech:
                    speech_onset_frames += 1
                    onset_time = speech_onset_frames * frame_duration

                    if onset_time >= SPEECH_ONSET_MIN_DURATION:
                        # Speech has been sustained long enough - transition to Phase 2
                        speech_started = True
                        silence_frames = 0
                        print(f"Speech onset detected after {onset_time:.2f}s")
                else:
                    # Reset onset counter on silence
                    speech_onset_frames = 0

                # Check max wait for speech onset
                if elapsed >= SPEECH_ONSET_MAX_WAIT:
                    print(f"No speech detected after {SPEECH_ONSET_MAX_WAIT}s - ending recording")
                    break

            else:
                # Phase 2: Speech has started - track silence
                if is_silent:
                    silence_frames += 1
                    silence_time = silence_frames * frame_duration

                    if silence_time >= POST_SPEECH_SILENCE_DURATION:
                        print(f"End of speech detected after {silence_time:.2f}s silence")
                        break
                else:
                    # Speech continues - reset silence counter
                    silence_frames = 0

                # Check max duration
                if elapsed >= MAX_RECORDING_DURATION:
                    print(f"Max duration ({MAX_RECORDING_DURATION}s) reached - ending recording")
                    break

        if not recorded_frames:
            print("No audio recorded")
            return None

        # Save to WAV file
        audio_data = np.concatenate(recorded_frames, axis=0)
        duration = len(audio_data) / self.mic_service.sample_rate

        # Calculate peak RMS
        audio_float = audio_data.astype(np.float32) / 32768.0
        peak_rms = np.sqrt(np.mean(audio_float ** 2))

        print(f"Recorded {duration:.2f}s (peak RMS: {peak_rms:.4f})")

        # Check if recording has meaningful content
        if duration < 0.3 or peak_rms < 0.005:
            print("Recording too short or too quiet - likely no speech")
            self.mic_service.save_debug_recording(recorded_frames, duration, peak_rms, "no_speech")
            return None

        temp_dir = tempfile.gettempdir()
        wav_path = os.path.join(temp_dir, f"friday_recording_{int(time.time())}.wav")

        with wave.open(wav_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.mic_service.sample_rate)
            wf.writeframes(audio_data.tobytes())

        return wav_path

    def _handle_uncertain_speech(self, wav_path: str):
        """Handle uncertain/empty speech with retry logic.

        - Speak "Sorry, I didn't catch that" (max 2 consecutive times)
        - After 2 failures: stay in conversation mode quietly, no more spoken retries
        - Keep waiting for speech (don't exit conversation mode)
        """
        # Calculate duration and peak RMS for debug logging
        try:
            import wave
            with wave.open(wav_path, 'rb') as wf:
                n_frames = wf.getnframes()
                sample_rate = wf.getframerate()
                duration = n_frames / sample_rate
        except Exception:
            duration = 0.0

        # Calculate peak RMS
        try:
            import numpy as np
            with wave.open(wav_path, 'rb') as wf:
                audio_bytes = wf.readframes(wf.getnframes())
            audio_data = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            peak_rms = np.sqrt(np.mean(audio_data ** 2))
        except Exception:
            peak_rms = 0.0

        # Save debug recording
        self.mic_service.save_debug_recording([], duration, peak_rms, "empty_transcript")

        # Clean up the WAV file
        try:
            import os
            if os.path.exists(wav_path):
                os.unlink(wav_path)
        except Exception:
            pass

        self._consecutive_failures += 1
        print(f"Empty transcription (failure {self._consecutive_failures}/{self._max_consecutive_failures})")

        if self._consecutive_failures <= self._max_consecutive_failures:
            # Speak retry message
            if self.speaker.is_available():
                self.speaker.speak("Sorry, I didn't catch that.", blocking=True)
            else:
                print("[Sorry, I didn't catch that.]")
        else:
            # Max retries reached - stay quiet but remain in conversation mode
            print("Max retries reached - staying in conversation mode silently")
            # Don't increment further

    # ---- Status ----

    def _report_state(self, state: str):
        """Update and report pipeline state."""
        with self._pipeline_lock:
            if self._pipeline_state != state:
                self._pipeline_state = state
                if self.on_state_changed:
                    try:
                        self.on_state_changed(state)
                    except Exception:
                        pass
                print(f"Pipeline state: {state}")

    def _set_mode(self, mic_mode: str, wake_word_paused: bool):
        """
        Unified mode setter that synchronizes microphone mode and wake-word state.

        This prevents drift between mic mode and wake-word pause state.

        State -> mic_mode -> wake_word_paused mapping:
        - standby (STATE_LISTENING): "wakeword", False
        - recording (STATE_RECORDING): "recording", True
        - processing (STATE_PROCESSING): "none", True
        - speaking (STATE_SPEAKING): "none", True
        - listening_for_next_question (STATE_LISTENING_CONVERSATION): "recording", True
        - returning to standby: "wakeword", False
        """
        import time
        self.mic_service.set_mode(mic_mode)
        if wake_word_paused:
            self.wake_word.pause()
        else:
            self.wake_word.resume()

        # Track mode history for tests
        self._mode_history.append((time.time(), self._pipeline_state, mic_mode, wake_word_paused))

    def get_mode_history(self) -> list:
        """Get the mode transition history for testing."""
        return self._mode_history.copy()

    def clear_mode_history(self):
        """Clear the mode transition history."""
        self._mode_history.clear()

    def get_status(self) -> dict:
        """Get current pipeline status."""
        with self._pipeline_lock:
            return {
                "state": self._pipeline_state,
                "voice_enabled": self.enabled,
                "microphone_enabled": self.mic_service.enabled,
                "wake_word_enabled": self.wake_word.enabled,
                "tts_available": self.speaker.is_available(),
                "stt_available": self.transcriber.is_available(),
                "conversation_mode": self._conversation_mode,
                "consecutive_failures": self._consecutive_failures,
            }