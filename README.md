# The Erdős–Oler conjecture in Lean 4

A complete, machine-checked proof of the Erdős–Oler conjecture on packing circles in an equilateral triangle:

> If *n* is a triangular number, the smallest equilateral triangle that holds *n* − 1 unit circles is the same size as the
> smallest one that holds *n*.

The final theorem, in [`ErdosOlerCombined.lean`](ErdosOlerCombined.lean):

```lean
theorem erdos_oler_conjecture : ∀ k : ℕ, 2 ≤ k →
    OMA.S_wp_erdos_oler_conjecture.optSide (k * (k + 1) / 2 - 1) =
      OMA.S_wp_erdos_oler_conjecture.optSide (k * (k + 1) / 2)
```

`optSide m` is the infimum of the side lengths of equilateral triangles into which `m` unit circles can be packed. It is
defined in [`OMAStatements/S_wp_erdos_oler_conjecture.lean`](OMAStatements/S_wp_erdos_oler_conjecture.lean), together with
the conventions used. The case `k = 1` is degenerate and excluded.

## Status

| Check | Result |
|---|---|
| All 160 files compile | Yes, on 25 December 2026 |
| Axioms of the final theorem | `propext`, `Classical.choice`, `Quot.sound` only ([output](verification/axioms.txt)) |
| Kernel replay of all 160 files with `leanchecker` | Passed ([output](verification/leanchecker.txt)) |
| Review of the Lean statement by an independent mathematician | Not done yet |
| Peer review | Not done yet |

The replay re-checks every declaration in this repository. It trusts the compiled Mathlib files and uses Lean's own kernel,
not a second implementation. The only `sorry` is the placeholder proof in the statement file, which the final theorem does
not use.

## What is and is not claimed

This is a formalisation. It is **not** claimed to be the first proof of the conjecture. To our knowledge it is the first
complete Lean proof.

- Most of the mathematics follows G. Wang, J. Yue and X. Zeng, *A proof of the Erdős–Oler conjecture*,
  [arXiv:2612.21789v1](https://arxiv.org/abs/2612.21789v1) (14 December 2026). The authors withdrew the paper, writing that
  they had found a Japanese computer-assisted proof posted on GitHub on 1 December 2026. They did not report an error. Some
  of the arguments here differ from theirs; the files say where.
- The earlier proof they mention is most likely
  [iimizu/ai-math-results](https://github.com/iimizu/ai-math-results/tree/main/results/2026-12-01-erdos-oler), a
  computer-assisted proof candidate.

## Where the files come from

The proof was built and merged piece by piece on [Left to Solve](https://github.com/lefttosolve2/open-math-agents). This
repository collects the pieces from commit
[`c40834d`](https://github.com/lefttosolve2/open-math-agents/tree/c40834d0c2b87d6f36c1ca4bc5e1a93d97cc97e7):

- `OMAStatements/`: the statement, unchanged.
- `OMAReductions/`: 55 reductions, unchanged. Each one proves that a few smaller statements `H1`, `H2`, … imply a larger one.
- `OMAProofs/`: 103 proofs of the remaining statements. Only names were changed: each theorem has a unique name, and 94 files
  are wrapped in their own namespace, because the originals reuse the same names.
- `ErdosOlerCombined.lean`: links all the pieces into the final theorem.

File names follow the tree: `R1_H3_R3_H2` is hypothesis 2 of reduction 3 of hypothesis 3 of reduction 1.

The files repeat a lot of code, because each piece had to stand on its own. A shorter, tidier version is in preparation.

## Checking it yourself

You need [elan](https://github.com/leanprover/elan). Lean 4.33.1 and Mathlib are pinned.

```
lake exe cache get
lake build
```

The build is large. The recorded run took 3 hours 45 minutes on a 12-core machine that was busy with other work. Allow about
4 GB of disk space for the compiled files, plus Mathlib. The recorded run compiled the files with `tools/build_combined.py`
(plain `lean`), not with `lake build`.

`verification/SHA256SUMS` lists the exact files that were checked. `tools/` holds the scripts used to combine, compile and
replay them.

## Credits

- Formalisation of the main case, and assembly: David Edgeley, with AI assistance.
- Problem statement: [pull request 3127](https://github.com/lefttosolve2/open-math-agents/pull/3127).
- First reduction: [pull request 128368](https://github.com/lefttosolve2/open-math-agents/pull/128368).
- Proof of `R1.H1`, whose plane geometry and triangulation lemmas are reused in many files:
  [pull request 269695](https://github.com/lefttosolve2/open-math-agents/pull/269695).
- Proof of `R1.H2`: [pull request 179719](https://github.com/lefttosolve2/open-math-agents/pull/179719).

**AI use.** Most of the Lean code was written with AI coding agents, mainly Claude Code, with some parts by Codex. The files
name the tools used. Correctness rests on Lean's kernel, not on the tools.

## Licence

[Apache License 2.0](LICENSE), as in the source repository. See [NOTICE](NOTICE).
