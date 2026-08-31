## BUILD LOOP (L1)

  1. Read CURRENT.md + implementation-notes.html
  2. Run G0 existence pre-flight — is this milestone already built?
     If yes: update CURRENT.md and skip to next milestone.
  3. Implement the milestone. Touch only the files in its freeze boundary.
  4. Run the demo command. Paste exit code.
  5. If exit ≠ 0: enter L2 DEBUG loop.
  6. If exit = 0: enter L4 VERIFY.

---

## DEBUG LOOP (L2)

  1. Read error output in full.
  2. Identify root cause (do not guess — read the traceback).
  3. Fix one thing. Rerun demo command.
  4. After 3 failed iterations: enter L3 RESEARCH.

---

## RESEARCH LOOP (L3)

  1. Search official documentation for the failing component.
  2. Write finding into wiki/log.md with date + source URL.
  3. Apply finding. Return to L1.

---

## VERIFY (L4) — always a separate context

  New context. Read: DONE.html gates, context-graph.json invariants,
  demo command output, test output.

  Ask:
    - Does the output prove the milestone is done?
    - Do all invariants hold?
    - Are there any fabricated results?

  Verdict: PASS or FAIL with specific reason.

---

## HEALTH CHECK (L5 — run before every new session)

  make lint && make typecheck && make test && make demo

  If any fail: fix before proceeding.

---

## ANTI-SLOP GATES (apply inside every L1 iteration)

  Gate 1: Did you read CURRENT.md before writing code? (Y/N)
  Gate 2: Is the demo command defined for this milestone? (Y/N)
  Gate 3: Did you run the demo command and paste the exit code? (Y/N)
  Gate 4: Does the output contain any fabricated data or metrics? (Y/N — must be N)
  Gate 5: Are all INV-00X invariants satisfied? (Y/N)

  Proceed only when all 5 gates pass.
