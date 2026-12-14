import time, importlib
llm = importlib.import_module("friday.brain.llm")
orig = llm.chat
def traced(*a, **k):
    t = time.time(); r = orig(*a, **k)
    print(f"[OLLAMA CALL] {time.time()-t:.1f}s think={k.get('think')} msgs={len(k.get('messages', []))} chars={sum(len(m.get('content','')) for m in k.get('messages', []))}")
    return r
llm.chat = traced

from friday.core.friday import Friday
f = Friday()
for q in ("What is 2 plus 2?", "What is the capital of France?"):
    t = time.time(); ans = f.ask(q, voice_mode=True)
    print(f"ask {time.time()-t:.1f}s -> {str(ans)[:200]!r}\n")
