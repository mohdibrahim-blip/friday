import time, importlib, traceback, os
llm = importlib.import_module("friday.brain.llm")
orig = llm.chat
def traced(*a, **k):
    stack = [f"{os.path.basename(f.filename)}:{f.name}:{f.lineno}" for f in traceback.extract_stack(limit=6)[:-1]]
    t = time.time(); r = orig(*a, **k)
    first = (k.get("messages") or [{}])[0].get("content", "")[:100].replace("\n", " ")
    print(f"[CALL] {time.time()-t:.1f}s think={k.get('think')} via {' <- '.join(reversed(stack))}")
    print(f"       first msg: {first!r}")
    return r
llm.chat = traced

from friday.core.friday import Friday
f = Friday()
for q in ("What is the capital of France?", "What is the capital of Italy?", "Who wrote Hamlet?"):
    t = time.time(); ans = f.ask(q, voice_mode=True)
    print(f"ask {time.time()-t:.1f}s -> {str(ans)[:120]!r}\n")
