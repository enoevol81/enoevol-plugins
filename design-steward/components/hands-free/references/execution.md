# Run ledger

Keep one ledger, `run.json`, in the run directory. You maintain it by editing the file.
It is project-local and stays out of version control unless the user wants it shared.

```json
{
  "schemaVersion": 1,
  "outcome": "Implement the approved button change and verify desktop and mobile",
  "constraints": ["Preserve unrelated edits", "No publication requested"],
  "nextAction": "Apply the approved radius",
  "steps": [
    { "id": "implement", "dependsOn": [], "issueIds": ["session:note_001"],
      "acceptance": "Button uses the approved radius", "status": "pending",
      "evidence": [], "result": "" },
    { "id": "verify", "dependsOn": ["implement"],
      "acceptance": "Desktop and mobile checks pass", "status": "pending",
      "evidence": [], "result": "" }
  ]
}
```

Step status is `pending`, `running`, `blocked` or `complete`.

## Rules

- Write the ledger before the first change. Never replace an existing one: resume it, or
  start a new run directory.
- Start a step only when everything it depends on is complete. Dependencies cannot loop.
- Mark a step complete only with evidence that exists. For each evidence file, record its
  path and its content hash (`git hash-object <file>` prints one). List the source files
  you changed as evidence, alongside check results.
- For a blocked step, record the reason and the next action.
- Save the ledger after every status change, so an interruption loses at most one step.

## Resuming

1. Hash every evidence file of every complete step again. If one is missing or differs,
   that step is stale: set it back to `pending`.
2. Set every step that depends on a stale step back to `pending` too.
3. Set `running` steps back to `pending`. Look again at `blocked` ones.
4. Tell the user what is still complete, what was reopened and why, then continue from
   the first step that is ready.

Without a browser, visual verification stays open. The ledger records work; it does not
grant authorization, and it does not enforce a time or cost limit.
