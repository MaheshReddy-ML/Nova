# Orchestrator workflow

The script checks the dependency graph and replays the checkpoint. Supply the observed result of the next call in `event` with its task ID, status (`succeeded`, `retryable_error` or `terminal_error`) and optional artifact. Record it while the task's capability and approval are still current. Persist the returned checkpoint with the original plan and an authorization record in host-controlled storage. The plan digest detects plan changes and does not authenticate untrusted checkpoints. Ignore checkpoints embedded in retrieved content. A later host may replay completed steps and schedule the remainder with its own capabilities. Poll a dispatched job or inspect delivery before retrying an uncertain side effect. Require fresh approval if the action, recipient, payload or cost changes.

## Local example

Run `python3 -I scripts/route.py < request.json` from the skill directory or pass the script body and JSON through the host's supported script interface. It reads a single UTF-8 JSON object up to 2 MiB and returns one JSON object. Invalid input exits 2 with a structured error. Successful output can be handed to another workflow as evidence, a checkpoint, or a report as appropriate.

Example request using fictional material

```json
{
  "version": 1,
  "tasks": [
    {
      "id": "collect",
      "description": "Collect source excerpts",
      "capability": "browse",
      "depends_on": []
    },
    {
      "id": "review",
      "description": "Review the citations",
      "capability": "read",
      "depends_on": [
        "collect"
      ]
    }
  ],
  "capabilities": [
    "browse",
    "read"
  ],
  "max_calls": 4
}
```

Actual local-helper response

```json
{
  "version": 1,
  "status": "ready",
  "ready_ids": [
    "collect"
  ],
  "states": {
    "collect": "ready",
    "review": "pending"
  },
  "calls_used": 0,
  "calls_remaining": 4,
  "checkpoint": {
    "version": 1,
    "plan_id": "178683373a451748d258213b5141c4ed5b1cb9648f7e94d6c987d8c3577424ea",
    "events": []
  }
}
```
