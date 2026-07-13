import numpy as np
import sounddevice as sd

from openwakeword.model import Model


class WakeWord:

    def __init__(self):

        self.model = Model()

        self.sample_rate = 16000

        self.chunk = 1280

    def wait(self):

        print("Listening...")

        with sd.InputStream(

            samplerate=self.sample_rate,

            channels=1,

            dtype=np.int16,

            blocksize=self.chunk,

        ) as stream:

            while True:

                audio, _ = stream.read(self.chunk)

                prediction = self.model.predict(audio.flatten())

                for wakeword, score in prediction.items():

                    if score > 0.60:

                        print(f"{wakeword} detected")

                        return wakeword