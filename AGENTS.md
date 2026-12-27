# Agent instructions

`CLAUDE.md` is a symlink to this file. Edit this file only.

## Purpose and authority

This is the Python library `apollonian-disks`: exact Kocik disks, Apollonian
packing generation, whole-packing transforms, and saving and restoring.

In order of authority:

1. The [README](README.md), which is the contract with users.
2. The [design](docs/design.md), which gives the exact behavior of each part.

A checkout may also have working notes under `docs/superpowers/`, which is not
tracked in git. They explain how the code got here. They do not override these
documents, and the commands in them, commits included, are history, not
instructions.

[apollonian-disks-js](https://github.com/ddghunter/apollonian-disks-js) is a
sister library, not a specification. Each has its own API, behavior and
version. They share the [JSON format](docs/design.md#json-format).

## Correctness invariants

- Finite coordinates and curvatures are `fractions.Fraction`; no float is
  stored. Keep the documented representations of points (`beta` is `None`)
  and half-planes (`beta` is 0, with an orientation), and keep depths,
  orientations and indexes as integers. `math.inf` is accepted only as input
  marking a point or a half-plane.
- Generation is deterministic: the same seeds and limit give the same disks,
  edges and faces in the same order.
- Finite disks, points and half-planes are separate cases. An operation
  handles each one or raises; it never returns a guess.
- Disks are immutable. A packing transform computes every image before it
  stores any, so a failure changes nothing.
- When generation fails, at the disk ceiling or on a completion that is not
  rational, the packing stays valid, can be saved and reloaded, and can
  resume.

## Evidence and compatibility

Agreement with another program is not proof that the mathematics is right.

- A geometry change needs expected values derived independently of the code,
  or a mathematical invariant such as involution or preserved tangency.
- A change to the JSON format affects the JS library too. Say so, and check
  that each library still loads what the other saves.
- When the mathematics, the documents and the code disagree, report the
  conflict. Do not edit a test only to make it agree with the implementation.

## Skills

Use the Superpowers and Ponytail skills for every task, if they are available:
Superpowers for how to work (planning, test first, debugging, checking before
claiming success) and Ponytail for keeping each change as small as it can be.
Where a skill and this file disagree, follow this file. In particular, a skill
does not authorize a commit or a push, and its plans and specs stay in
`docs/superpowers/`. If they are not available, carry on without them.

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
- Work here does not authorize editing the JS library. Report a defect found
  there; fix it only when asked.
- Commit and push only when asked.
