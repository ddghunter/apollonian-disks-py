# Agent instructions

`CLAUDE.md` is a symlink to this file. Edit this file only.

## Purpose and authority

This is the Python port of
[apollonian-disks-js](https://github.com/ddghunter/apollonian-disks-js): exact
Kocik disks, Apollonian packing generation, whole-packing transforms, and JSON
that either library reads.

In order of authority (`docs/` is not tracked in git, so a checkout may lack
the spec and the plan):

1. The design spec, `docs/superpowers/specs/2026-11-11-python-port-design.md`.
   Where it is silent, the behavior of the JS library is the compatibility
   reference.
2. The [README](README.md), which is the contract with users.
3. The implementation plan, `docs/superpowers/plans/2026-11-11-python-port.md`.
   It cannot override the spec. Its commands, commits included, record the
   original implementation workflow; they do not authorize executing those
   steps in the current task.

Differences from JS are deliberate only when the spec states them (its
"Out of scope" and "Approach" sections) or the README does ("Not ported"):
no worker jobs or `generateBatch`, `ValueError` for every error, snake_case
names, `KocikDisk` objects in place of string records.

## Correctness invariants

- Finite coordinates and curvatures are `fractions.Fraction`; no float is
  stored. Keep the documented representations of points (`beta` is `None`)
  and half-planes (`beta` is 0, with an orientation), and keep depths,
  orientations and indexes as integers. `math.inf` is accepted only as input
  marking a point or a half-plane.
- Disks, edges and faces are generated in the same order as JS, so the same
  seeds and limit serialize to identical JSON.
- Finite disks, points and half-planes are separate cases. An operation
  handles each one or raises; it never returns a guess.
- Disks are immutable. A packing transform computes every image before it
  stores any, so a failure changes nothing.
- When generation fails, at the disk ceiling or on a completion that is not
  rational, the packing stays valid, can be saved and reloaded, and can
  resume.

## Evidence and compatibility

Matching JS proves compatibility, not mathematical correctness.

- A geometry change needs expected values derived independently of the code,
  or a mathematical invariant such as involution or preserved tangency.
- A change to ported behavior needs a focused comparison with JS, where JS
  has that behavior: the same inputs, with equal results or equal JSON.
- When the mathematics, the documents and the JS behavior disagree, report
  the conflict. Do not quietly change the compatibility contract, and do not
  edit a test only to make it agree with the implementation.

## Workflow

Setup is `uv sync`; see [Development](README.md#development). All of these
must pass:

```bash
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy --strict src
```

Write the test first. Spelling is American: "center". The files in
`tests/data` come from other programs, as
[tests/data/README.md](tests/data/README.md) describes; do not edit them by
hand.

## Scope

- Keep to what the task asks. A review-only task changes no files.
- Leave unrelated changes in the working tree alone.
- The JS library is normally checked out beside this repository. Reading it
  does not authorize editing it. Report a defect found there; fix it only
  when asked.
- Commit and push only when asked.
