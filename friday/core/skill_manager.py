class SkillManager:

    def __init__(self):

        self.skills = {}

    def register(self, name, skill):

        self.skills[name] = skill

    def execute(self, name, prompt):

        if name not in self.skills:

            return None

        return self.skills[name].execute(prompt)
    