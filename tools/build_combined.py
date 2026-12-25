"""build_combined.py <combined dir> <formal-conjectures dir> <workers> [module ...]
Compiles plan.json in dependency order with plain `lean -o`, reusing finished modules. Waits when free RAM is low."""
import sys, json, subprocess, os, time, ctypes, hashlib, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
C, FC, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]); only = set(sys.argv[4:])
B, O, L = C / "build", C / "olean", C / "logs"; O.mkdir(exist_ok=True); L.mkdir(exist_ok=True)
mods = json.loads((C / "plan.json").read_text(encoding="utf-8"))
if only:
    todo, keep = list(only), set()
    while todo:
        m = todo.pop()
        if m not in keep: keep.add(m); todo += mods[m]
    mods = {m: d for m, d in mods.items() if m in keep}
libs = [O] + sorted(p for p in (FC / ".lake/packages").glob("*/.lake/build/lib/lean") if p.is_dir())
env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, libs))); env.pop("LEAN_SRC_PATH", None)
tc = (FC / "lean-toolchain").read_text().strip()
class MS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]
def free():
    s = MS(); s.l = ctypes.sizeof(s); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.x1 / 2**30
gate = threading.Lock(); key = {}
def one(m):
    src = B / (m.replace(".", "/") + ".lean"); ol = O / (m.replace(".", "/") + ".olean"); ol.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(src.read_bytes() + "".join(key[d] for d in mods[m]).encode()).hexdigest(); key[m] = h; st = L / (m + ".key")
    if ol.exists() and st.exists() and st.read_text() == h: return m, 0, 0.0, "cached"
    with gate:
        while free() < 14: time.sleep(5)
        t = time.time(); tmp = ol.with_suffix(".tmp")
        p = subprocess.Popen(["lean", "+" + tc, "-o", str(tmp), str(src)] if False else ["elan", "run", tc, "lean", "-o", str(tmp), str(src)], cwd=C, env=env, stdout=open(L / (m + ".log"), "wb"), stderr=subprocess.STDOUT, creationflags=0x4000)
        time.sleep(2)
    try: rc = p.wait(timeout=5400)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); rc = 99
    if rc == 0: os.replace(tmp, ol); st.write_text(h)
    return m, rc, time.time() - t, "ok" if rc == 0 else "FAIL"
done, bad, run, t0 = set(), set(), {}, time.time()
size = lambda m: (B / (m.replace(".", "/") + ".lean")).stat().st_size
with ThreadPoolExecutor(N) as ex:
    while True:
        for m in sorted((m for m in mods if m not in done | bad and m not in run.values() and all(d in done for d in mods[m])), key=size, reverse=True):
            if len(run) < N: run[ex.submit(one, m)] = m
        if not run: break
        for f in wait(run, return_when=FIRST_COMPLETED)[0]:
            m, rc, s, w = f.result(); run.pop(f); (done if rc == 0 else bad).add(m)
            print(f"[{len(done)}/{len(mods)}] {w} {s:.0f}s total {(time.time()-t0)/60:.1f}m {m[-70:]}", flush=True)
            if rc: print((L / (m + ".log")).read_text(encoding="utf-8", errors="replace")[:1500], flush=True)
print("FINISHED", len(done), "ok", len(bad), "failed", len(mods) - len(done) - len(bad), "blocked", flush=True)
r = L / "ErdosOlerCombined.log"
if "ErdosOlerCombined" in done: print(r.read_text(encoding="utf-8", errors="replace"))
