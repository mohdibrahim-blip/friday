from friday.voice.wakeword import WakeWord
from friday.voice.recorder import Recorder
from friday.voice.transcriber import Transcriber

wake = WakeWord()

recorder = Recorder()

stt = Transcriber()

while True:

    wake.wait()

    audio = recorder.record()

    text = stt.transcribe(audio)

    print(text)
    

