"""gen_combined.py <combined dir>: reads src/ (checkout of main), writes build/ (Lean sources) and plan.json.
Reductions and the statement are copied byte for byte. Proofs get only: OMA.solution renamed to a unique name and,
where two used proofs declare the same public name, a wrapping namespace."""
import sys, re, json, hashlib, collections
from pathlib import Path
C = Path(sys.argv[1]); S = C / "src"; B = C / "build"; P = "wp-erdos-oler-conjecture"
sys.stdout.reconfigure(encoding="utf-8")
san = lambda x: re.sub(r"[^A-Za-z0-9]", "_", x)
rd = lambda p: p.read_text(encoding="utf-8")
reds = {p.name[:-5]: rd(p) for p in (S / "reductions").glob(P + "*.lean")}
prf = {p.name[:-5]: rd(p) for p in (S / "proofs").glob(P + "*.lean")}
H = {r: sorted(set(re.findall(r"^\s*(?:abbrev|def)\s+(H\d+)\b", t, re.M))) for r, t in reds.items()}
kids = collections.defaultdict(list)
for r in sorted(reds): kids[r.rsplit(".", 1)[0]].append(r)
memo = {}
def ok(x):
    if x not in memo: memo[x] = x in prf or any(H[r] and all(ok(f"{r}.{h}") for h in H[r]) for r in kids[x])
    return memo[x]
if not ok(P): sys.exit("TREE NOT CLOSED")
useP, useR, thms = [], [], []
def build(x):
    n = "N" + san(x[len(P):]) if x != P else "erdos_oler"
    ty = "type_of% @OMA.S_wp_erdos_oler_conjecture.main" if x == P else "OMA.R_%s.%s" % (san(x.rsplit(".", 1)[0]), x.rsplit(".", 1)[1])
    if x in prf:
        useP.append(x); term = f"@OMA.P_{san(x)}.solution"
    else:
        r = next(r for r in kids[x] if H[r] and all(ok(f"{r}.{h}") for h in H[r]))
        useR.append(r); term = f"OMA.R_{san(r)}.main " + " ".join(build(f"{r}.{h}") for h in H[r])
    thms.append(f"theorem {n} : {ty} :=\n  {term}\n"); return n
build(P)
allR = set(useR)
imp = lambda t: re.findall(r"^\s*(?:public\s+)?import\s+(\S+)", t, re.M)
byMod = {"OMAReductions.R_" + san(r): r for r in reds}
todo = [m for x in useP for m in imp(prf[x])] + [m for r in useR for m in imp(reds[r])]
while todo:
    r = byMod.get(todo.pop())
    if r and r not in allR: allR.add(r); todo += imp(reds[r])
def decls(t):
    t = re.sub(r"/-.*?-/", " ", t, flags=re.S); t = re.sub(r"--.*", "", t); st, out = [], set()
    for l in t.splitlines():
        if m := re.match(r"\s*namespace\s+(\S+)", l): st.append(("n", m[1])); continue
        if m := re.match(r"\s*(?:noncomputable\s+)?section\b\s*(\S*)", l): st.append(("s", m[1])); continue
        if re.match(r"\s*end\s*[\w.«»]*\s*$", l) and st: st.pop(); continue
        if re.search(r"\bprivate\b", l): continue
        m = re.match(r"\s*(?:@\[[^\]]*\]\s*)*(?:(?:noncomputable|protected|unsafe|partial|nonrec|local|scoped)\s+)*(theorem|lemma|def|abbrev|structure|inductive|class|instance|opaque|axiom)\s+([^\s:({\[]+)?", l)
        if m:
            nm = m[2] or "«anon instance»"
            out.add(nm[7:] if nm.startswith("_root_.") else ".".join([s[1] for s in st if s[0] == "n"] + [nm]))
    return out
D = {x: decls(prf[x]) - {"OMA.solution"} for x in useP}
cnt = collections.Counter(n for d in D.values() for n in d)
wrap = {x for x in useP if any(cnt[n] > 1 for n in D[x])}
for d in ("OMAReductions", "OMAStatements", "OMAProofs"): (B / d).mkdir(parents=True, exist_ok=True)
def put(p, data):
    if not p.exists() or p.read_bytes() != data: p.write_bytes(data)
mods = {}
s = S / "statements" / (P + ".lean"); m = "OMAStatements.S_" + san(P); put(B / (m.replace(".", "/") + ".lean"), s.read_bytes()); mods[m] = []
for r in sorted(allR):
    m = "OMAReductions.R_" + san(r); put(B / (m.replace(".", "/") + ".lean"), (S / "reductions" / (r + ".lean")).read_bytes()); mods[m] = [i for i in imp(reds[r]) if i.startswith("OMA")]
odd = []
for x in useP:
    t = prf[x]; m = "OMAProofs.P_" + san(x); new = f"OMA.P_{san(x)}.solution"
    k = len(re.findall(r"\bOMA\.solution\b", t)); inside = re.search(r"^\s*theorem\s+solution\b", t, re.M)
    if k != 1 or inside: odd.append((x[len(P):], k, bool(inside)))
    t = re.sub(r"\bOMA\.solution\b", ("_root_." if x in wrap else "") + new, t)
    if x in wrap:
        hits = list(re.finditer(r"^\s*(?:public\s+)?import\s+\S+.*$", t, re.M)); e = hits[-1].end(); ns = "W_" + san(x[len(P):])
        t = t.replace("_root_.ErdosOler.", f"_root_.{ns}.ErdosOler.")
        t = t[:e] + f"\nnamespace {ns}\n" + t[e:].rstrip() + f"\n\nend {ns}\n"
    put(B / (m.replace(".", "/") + ".lean"), t.encode()); mods[m] = [i for i in imp(t) if i.startswith("OMA")]
root = "".join(f"import {m}\n" for m in sorted(mods) if not m.startswith("OMAS")) + "import OMAStatements.S_" + san(P) + "\n\nnamespace OMA.Combined\n\n" + "\n".join(thms) + """
end OMA.Combined

/-- The original statement, written out independently of the file it comes from. -/
theorem erdos_oler_conjecture : ∀ k : ℕ, 2 ≤ k →
    OMA.S_wp_erdos_oler_conjecture.optSide (k * (k + 1) / 2 - 1) =
      OMA.S_wp_erdos_oler_conjecture.optSide (k * (k + 1) / 2) :=
  OMA.Combined.erdos_oler

#check @erdos_oler_conjecture
#print axioms erdos_oler_conjecture
"""
put(B / "ErdosOlerCombined.lean", root.encode()); mods["ErdosOlerCombined"] = sorted(mods)
(C / "plan.json").write_text(json.dumps(mods, indent=1), encoding="utf-8")
print("proofs used", len(useP), "of", len(prf), "| reductions used", len(useR), "copied", len(allR), "of", len(reds))
print("not used:", [x[len(P):] for x in prf if x not in useP], [r[len(P):] for r in reds if r not in allR])
print("proofs wrapped in a namespace", len(wrap), "| files with an unusual solution line", odd)
print("missing imports", sorted({i for v in mods.values() for i in v} - set(mods)))
print("private-only suspicious words:", {w: sum(bool(re.search(r"\b%s\b" % w, prf[x])) for x in useP) for w in ("sorry", "native_decide", "axiom", "implemented_by", "debug.skipKernelTC")})
print("biggest:", sorted(((len(prf[x]) // 1024, x[len(P):]) for x in useP), reverse=True)[:5])
