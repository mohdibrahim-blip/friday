import time
from ollama import chat
from friday.config.config import MODEL_NAME


class LLM:

    def __init__(self, model=MODEL_NAME, keep_alive="10m"):

        self.model = model
        self.keep_alive = keep_alive

    def generate(self, messages, voice_mode=False, think=None, stream=False):

        # Default think=False for voice_mode and for classification/JSON tasks
        if think is None:
            think = False if voice_mode else None

        start = time.perf_counter()
        response = chat(
            model=self.model,
            messages=messages,
            think=think,
            stream=stream,
            keep_alive=self.keep_alive,
        )
        elapsed = time.perf_counter() - start

        # Timing log for profiling
        mode = "voice" if voice_mode else "chat"
        think_str = "think=False" if think is False else ("think=True" if think is True else "think=default")
        print(f"[TIMING] LLM.generate mode={mode} {think_str} took {elapsed:.3f}s")

        return response["message"]["content"]