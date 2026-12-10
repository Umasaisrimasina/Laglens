# A test failed: review only this (same chat, or a new one if context is large)

Failing test output:
```
<paste the failure>
```

1. Read only the failing test, the module under test, and the `docs/02` section for that module.
2. Find the **root cause**.
   - Fix the code.
   - Change the test only if it contradicts `docs/02`; then say why.
3. Re-run `scripts/test.sh`.
4. If it still fails after **2 attempts**, stop:
   - write the issue in `HANDOFF.md` and under `STATUS.md` → Blocked;
   - tell me to switch to the strongest model for one more attempt (`docs/11_KIRO_WORKFLOW.md` §2).
5. Don't refactor unrelated code.
