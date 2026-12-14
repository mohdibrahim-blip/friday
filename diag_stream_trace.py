import time, threading, traceback
import sounddevice as sd

print("sounddevice", sd.__version__)
print("default device:", sd.default.device)

def wrap(name):
    orig = getattr(sd._StreamBase, name)
    def w(self, *a, **k):
        print(f"\n[TRACE] {name}() on {type(self).__name__} "
              f"id={id(self)} thread={threading.current_thread().name}")
        traceback.print_stack(limit=6)
        return orig(self, *a, **k)
    setattr(sd._StreamBase, name, w)

for n in ("start", "stop", "abort", "close"):
    wrap(n)

orig_init = sd._StreamBase.__init__
def init(self, *a, **k):
    print(f"\n[TRACE] created {type(self).__name__} id={id(self)} "
          f"samplerate={k.get('samplerate')} blocksize={k.get('blocksize')}")
    traceback.print_stack(limit=5)
    return orig_init(self, *a, **k)
sd._StreamBase.__init__ = init

orig_sdstop = sd.stop
def sdstop(*a, **k):
    print("\n[TRACE] sd.stop() called")
    traceback.print_stack(limit=5)
    return orig_sdstop(*a, **k)
sd.stop = sdstop

from friday.voice.listener import VoicePipeline
p = VoicePipeline(greeting_on_start=True)
p.enable_voice()
print("\n[KEEPALIVE] process staying alive for 30s")
time.sleep(30)
print("[KEEPALIVE] done")
