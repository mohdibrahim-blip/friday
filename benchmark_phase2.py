#!/usr/bin/env python3
"""
Phase 2 Baseline Performance Benchmark
Measures:
- Cold/warm process startup (separate subprocess runs)
- Friday() construction time
- Router deterministic routing overhead (no LLM)
- Router AI classifier path (LLM calls)
- Direct LLM.generate() inference latency
- Brain.ask() full path (retriever + generate)
- Friday.ask() end-to-end for various routes
- RAM (process + system + ollama) and VRAM usage
"""

import time
import json
import subprocess
import sys
import os
import ctypes
from ctypes import wintypes
import gc

# ============ Windows Memory APIs ============

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]

GlobalMemoryStatusEx = ctypes.windll.kernel32.GlobalMemoryStatusEx
GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
GlobalMemoryStatusEx.restype = wintypes.BOOL

OpenProcess = ctypes.windll.kernel32.OpenProcess
OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
OpenProcess.restype = wintypes.HANDLE

CloseHandle = ctypes.windll.kernel32.CloseHandle
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL

class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]

GetProcessMemoryInfo = ctypes.windll.psapi.GetProcessMemoryInfo
GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD]
GetProcessMemoryInfo.restype = wintypes.BOOL

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010

def get_system_memory():
    """Returns (total_mb, available_mb, used_mb)"""
    mem = MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    GlobalMemoryStatusEx(ctypes.byref(mem))
    return (
        mem.ullTotalPhys / 1024 / 1024,
        mem.ullAvailPhys / 1024 / 1024,
        (mem.ullTotalPhys - mem.ullAvailPhys) / 1024 / 1024
    )

def get_process_memory(pid=None):
    """Returns process working set in MB"""
    if pid is None:
        pid = os.getpid()
    h = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not h:
        return None
    try:
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        if GetProcessMemoryInfo(h, ctypes.byref(pmc), ctypes.sizeof(pmc)):
            return pmc.WorkingSetSize / 1024 / 1024
        return None
    finally:
        CloseHandle(h)

def get_vram():
    """Returns (used_mb, total_mb) via nvidia-smi"""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL, text=True
        )
        used, total = map(int, out.strip().split(","))
        return used, total
    except Exception:
        return None, None

def get_ollama_pids():
    """Returns list of ollama process PIDs"""
    pids = []
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq ollama.exe", "/FO", "CSV"],
            stderr=subprocess.DEVNULL, text=True
        )
        for line in out.strip().splitlines()[1:]:
            parts = line.strip().strip('"').split('","')
            if len(parts) >= 2:
                pids.append(int(parts[1]))
    except Exception:
        pass
    return pids

def get_ollama_memory():
    """Sum of working set for all ollama processes"""
    total = 0.0
    for pid in get_ollama_pids():
        mem = get_process_memory(pid)
        if mem:
            total += mem
    return total

# ============ Benchmark Helpers ============

def run_cold_start_measurement():
    """Spawn fresh python subprocess to measure cold Friday() construction"""
    script = """
import time
import sys
sys.path.insert(0, r'C:/Users/mohdi/OneDrive/Desktop/Friday')

# Time just Friday() construction (imports already done)
from friday.core.friday import Friday

t0 = time.perf_counter()
f = Friday()
t1 = time.perf_counter()
print(f"FRIDAY_CONSTRUCT,{t1-t0:.4f}")

# Time a simple deterministic ask
t2 = time.perf_counter()
ans = f.ask("What time is it?")
t3 = time.perf_counter()
print(f"ASK_TIME,{t3-t2:.4f}")
"""
    # Use -u for unbuffered output
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", script],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    stdout, stderr = proc.communicate(timeout=120)
    return stdout, stderr

def measure_router_only(friday, prompt, iterations=3):
    """Measure router.route() only — pure Python routing"""
    from friday.core.router import Router
    router = friday.router
    times = []
    for _ in range(iterations):
        gc.collect()
        t0 = time.perf_counter()
        route = router.route(prompt)
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return min(times), sum(times)/len(times), route

def measure_direct_llm(iterations=3):
    """Measure raw LLM.generate() latency"""
    from friday.brain.llm import LLM
    llm = LLM()
    # Warm-up call (Ollama loads model)
    llm.generate([{"role": "user", "content": "Say OK"}])

    times = []
    for _ in range(iterations):
        gc.collect()
        t0 = time.perf_counter()
        resp = llm.generate([{"role": "user", "content": "Say OK"}])
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return min(times), sum(times)/len(times)

def measure_brain_ask(iterations=3):
    """Measure Brain.ask() full path (retriever + generate)"""
    from friday.brain.brain import Brain
    from friday.memory.manager import MemoryManager
    brain = Brain(memory_manager=MemoryManager())
    times = []
    for _ in range(iterations):
        gc.collect()
        t0 = time.perf_counter()
        resp = brain.ask([{"role": "user", "content": "Hello"}])
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return min(times), sum(times)/len(times)

def measure_friday_ask(friday, prompt, iterations=1):
    """Measure full Friday.ask() end-to-end"""
    times = []
    for _ in range(iterations):
        gc.collect()
        t0 = time.perf_counter()
        resp = friday.ask(prompt)
        t1 = time.perf_counter()
        times.append((t1 - t0, resp))
    return times

# ============ Main ============

def main():
    print("=" * 60)
    print("PHASE 2 BASELINE PERFORMANCE BENCHMARK")
    print("=" * 60)

    results = {}

    # System info
    print("\n--- SYSTEM MEMORY (before any FRIDAY) ---")
    total, avail, used = get_system_memory()
    print(f"System RAM: {total:.0f} MB total, {avail:.0f} MB available, {used:.0f} MB used")

    vram_used, vram_total = get_vram()
    if vram_used is not None:
        print(f"VRAM: {vram_used} MB / {vram_total} MB used")
    else:
        print("VRAM: nvidia-smi unavailable")

    # ---------- COLD START (subprocess) ----------
    print("\n--- COLD START MEASUREMENT (fresh process) ---")
    print("Run 1 (cold file cache)...")
    stdout1, stderr1 = run_cold_start_measurement()
    if stderr1:
        print(f"  stderr: {stderr1[:500]}")
    for line in stdout1.strip().splitlines():
        print(f"  {line}")

    print("Run 2 (warm file cache)...")
    stdout2, stderr2 = run_cold_start_measurement()
    if stderr2:
        print(f"  stderr: {stderr2[:500]}")
    for line in stdout2.strip().splitlines():
        print(f"  {line}")

    # Parse cold start results
    cold_construct = None
    for line in stdout1.splitlines():
        if line.startswith("FRIDAY_CONSTRUCT,"):
            cold_construct = float(line.split(",")[1])
    warm_construct = None
    for line in stdout2.splitlines():
        if line.startswith("FRIDAY_CONSTRUCT,"):
            warm_construct = float(line.split(",")[1])

    results["cold_construct"] = cold_construct
    results["warm_construct"] = warm_construct

    # ---------- IN-PROCESS WARM MEASUREMENTS ----------
    print("\n--- WARM PROCESS MEASUREMENTS ---")
    from friday.core.friday import Friday

    # Construct Friday (timed in-process)
    gc.collect()
    t0 = time.perf_counter()
    friday = Friday()
    t1 = time.perf_counter()
    construct_time = t1 - t0
    print(f"Friday() construction (warm in-process): {construct_time:.4f}s")
    results["warm_construct_inprocess"] = construct_time

    # Memory after Friday construction
    print(f"Python process RAM: {get_process_memory():.1f} MB")
    print(f"Ollama processes RAM: {get_ollama_memory():.1f} MB")
    vram_used, vram_total = get_vram()
    if vram_used is not None:
        print(f"VRAM after Friday(): {vram_used} MB / {vram_total} MB")

    # ---- Router deterministic routes (no LLM) ----
    print("\n--- ROUTER DETERMINISTIC ROUTES (no LLM) ---")
    det_prompts = [
        "What time is it?",
        "What is today?",
        "Calculate 2 plus 2",
    ]
    for p in det_prompts:
        min_t, avg_t, route = measure_router_only(friday, p, 5)
        print(f"  router.route('{p}') -> {route}: min={min_t*1000:.2f}ms, avg={avg_t*1000:.2f}ms")
        results[f"router_{route}"] = {"min_ms": min_t*1000, "avg_ms": avg_t*1000}

    # ---- Router classifier fallback ----
    print("\n--- ROUTER CLASSIFIER FALLBACK (LLM) ---")
    min_t, avg_t, route = measure_router_only(friday, "tell me a joke", 2)
    print(f"  router.route('tell me a joke') -> {route}: min={min_t:.2f}s, avg={avg_t:.2f}s")
    results["router_classifier"] = {"min_s": min_t, "avg_s": avg_t}

    # ---- Direct LLM ----
    print("\n--- DIRECT LLM.GENERATE() ---")
    min_t, avg_t = measure_direct_llm(3)
    print(f"  LLM.generate('Say OK'): min={min_t:.2f}s, avg={avg_t:.2f}s")
    results["direct_llm"] = {"min_s": min_t, "avg_s": avg_t}

    # ---- Brain.ask ----
    print("\n--- BRAIN.ASK() (retriever + generate) ---")
    min_t, avg_t = measure_brain_ask(2)
    print(f"  Brain.ask('Hello'): min={min_t:.2f}s, avg={avg_t:.2f}s")
    results["brain_ask"] = {"min_s": min_t, "avg_s": avg_t}

    # ---- Full Friday.ask for various routes ----
    print("\n--- FULL FRIDAY.ASK() END-TO-END ---")
    test_prompts = [
        ("What time is it?", "time_local (gate: analyzer)"),
        ("What is today?", "date_local (gate: skip 'what is')"),
        ("Calculate 2 plus 2", "calculator (gate: skip 'calculate')"),
        ("Open notepad", "app (gate: analyzer)"),
        ("Hi", "brain (gate: skip len<10)"),
    ]
    for prompt, desc in test_prompts:
        times = measure_friday_ask(friday, prompt, 1)
        elapsed, resp = times[0]
        print(f"  friday.ask('{prompt}') [{desc}]: {elapsed:.2f}s")
        print(f"    -> {resp[:80]}...")
        results[f"ask_{prompt.replace(' ', '_').replace('?','')}"] = {"elapsed_s": elapsed}

    # Final memory
    print("\n--- FINAL MEMORY ---")
    print(f"Python process RAM: {get_process_memory():.1f} MB")
    print(f"Ollama processes RAM: {get_ollama_memory():.1f} MB")
    vram_used, vram_total = get_vram()
    if vram_used is not None:
        print(f"VRAM final: {vram_used} MB / {vram_total} MB")

    # Save results
    with open("benchmark_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nResults saved to benchmark_results.json")

if __name__ == "__main__":
    main()