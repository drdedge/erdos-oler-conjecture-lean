"""replay_combined.py <combined dir> <formal-conjectures dir> <workers> [module ...]
Replays each module's declarations through Lean's kernel with leanchecker, one process per module.
Finished modules are remembered by the hash of their olean and those of their direct imports."""
import sys, json, subprocess, os, time, ctypes, hashlib, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
C, FC, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
O, L = C / "olean", C / "replay"; L.mkdir(exist_ok=True)
plan = json.loads((C / "plan.json").read_text(encoding="utf-8"))
mods = sys.argv[4:] or list(plan)
libs = [O] + sorted(p for p in (FC / ".lake/packages").glob("*/.lake/build/lib/lean") if p.is_dir())
env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, libs)))
tc = (FC / "lean-toolchain").read_text().strip()
class MS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]
def free():
    s = MS(); s.l = ctypes.sizeof(s); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.x1 / 2**30
gate = threading.Lock()
ol = lambda m: O / (m.replace(".", "/") + ".olean")
def one(m):
    if not ol(m).exists(): return m, 98, 0.0
    h = "".join(hashlib.sha256(ol(d).read_bytes()).hexdigest() for d in [m] + plan.get(m, []))
    st = L / (m + ".ok")
    if st.exists() and st.read_text() == h: return m, 0, 0.0
    with gate:
        while free() < 12: time.sleep(5)
        t = time.time()
        p = subprocess.Popen(["elan", "run", tc, "leanchecker", "-v", m], cwd=C, env=env, stdout=open(L / (m + ".log"), "wb"), stderr=subprocess.STDOUT, creationflags=0x4000)
        time.sleep(3)
    try: rc = p.wait(timeout=5400)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True); rc = 99
    if rc == 0: st.write_text(h)
    return m, rc, time.time() - t
t0 = time.time(); good = bad = 0
with ThreadPoolExecutor(N) as ex:
    for f in as_completed([ex.submit(one, m) for m in mods]):
        m, rc, s = f.result(); good += rc == 0; bad += rc != 0
        txt = (L / (m + ".log")).read_text(encoding="utf-8", errors="replace") if (L / (m + ".log")).exists() else ""
        print(f"[{good + bad}/{len(mods)}] {'ok' if rc == 0 else 'FAIL rc=%d' % rc} {s:.0f}s total {(time.time()-t0)/60:.1f}m {m[-70:]} | {len(txt.splitlines())} log lines", flush=True)
        if rc: print(txt[:1500], flush=True)
print("REPLAY FINISHED", good, "ok", bad, "failed of", len(mods), flush=True)
