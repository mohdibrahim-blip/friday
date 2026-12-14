import time
from friday.brain.llm import LLM
from friday.brain.prompt_builder import PromptBuilder

from friday.memory.manager import MemoryManager
from friday.memory.retriever import MemoryRetriever

from friday.planner.planner_prompt import PLANNER_PROMPT



class Brain:

    def __init__(self, memory_manager=None):

        self.llm = LLM()

        self.prompt_builder = PromptBuilder()

        self.memory_manager = memory_manager or MemoryManager()

        self.memory_retriever = MemoryRetriever()

    # -----------------------------------
    # Normal Conversation
    # -----------------------------------

    def ask(self, conversation, voice_mode=False, think=None, cached_facts=None, skip_retrieve=False):

        facts = self.memory_manager.load_facts()

        current_prompt = conversation[-1]["content"]

        # Skip retrieval for classification tasks (no memories needed)
        if skip_retrieve:
            relevant_facts = {}
            print(f"[TIMING] Brain.ask skipping retriever (skip_retrieve=True)")
        # Use cached retriever result if provided, otherwise retrieve
        elif cached_facts is not None:
            relevant_facts = cached_facts
            print(f"[TIMING] Brain.ask using cached retriever result")
        else:
            # Time the retriever
            start_retrieve = time.perf_counter()
            relevant_facts = self.memory_retriever.retrieve(current_prompt, facts)
            retrieve_time = time.perf_counter() - start_retrieve
            print(f"[TIMING] Brain.ask retrieve took {retrieve_time:.3f}s")

        messages = self.prompt_builder.build_chat(conversation, relevant_facts, voice_mode=voice_mode)

        # Default think=False for voice_mode and for classification tasks
        if think is None:
            think = False if voice_mode else None

        start_generate = time.perf_counter()
        answer = self.llm.generate(messages, voice_mode=voice_mode, think=think)
        generate_time = time.perf_counter() - start_generate
        print(f"[TIMING] Brain.ask generate took {generate_time:.3f}s")

        return answer

    # -----------------------------------
    # Planning Mode
    # -----------------------------------

    def plan(self, prompt: str):

       messages = [

        {
            "role": "system",
            "content": PLANNER_PROMPT
        },

        {
            "role": "user",
            "content": prompt
        }

    ]

       return self.llm.generate(messages)