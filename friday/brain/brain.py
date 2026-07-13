from friday.brain.llm import LLM
from friday.brain.prompt_builder import PromptBuilder

from friday.memory import MemoryManager
from friday.memory import MemoryRetriever


from friday.brain.llm import LLM
from friday.brain.prompt_builder import PromptBuilder

from friday.memory import MemoryManager
from friday.memory import MemoryRetriever
from friday.planner.planner_prompt import PLANNER_PROMPT



class Brain:

    def __init__(self):

        self.llm = LLM()

        self.prompt_builder = PromptBuilder()

        self.memory_manager = MemoryManager()

        self.memory_retriever = MemoryRetriever()

    # -----------------------------------
    # Normal Conversation
    # -----------------------------------

    def ask(self, conversation):

      facts = self.memory_manager.load_facts()

      current_prompt = conversation[-1]["content"]

      plan = self.plan(current_prompt)

      print("\n========== AI PLAN ==========")
      print(plan)

      relevant_facts = self.memory_retriever.retrieve(current_prompt,facts)

      messages = self.prompt_builder.build_chat(conversation,relevant_facts)
      return self.llm.generate(messages)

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