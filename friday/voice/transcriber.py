from moonshine import Moonshine


class Transcriber:

    def __init__(self):

        self.model = Moonshine()

    def transcribe(self, wav_path):

        return self.model.transcribe(wav_path)