# NOVA Orchestrator Pro

| Creator field | Value |
| --- | --- |
| ZIP filename | `nova-orchestrator-pro.zip` |
| Launch price | $5.99 one-time |
| Categories | Agents & Orchestration · Workflow Automation |
| Search tags | dependency checkpoints, resumable agent workflow, bounded calls, task approvals |
| Release version | 1.0.0 |

## Summary

Route dependent agent work with a bounded call budget, explicit approvals and a checkpoint you can resume.

## What it does

- Model tasks with dependencies and named host capabilities.
- Reject events that are out of order, over budget or missing approval.
- Return next ready tasks and a plan-bound checkpoint for another session.

## Who it’s for

Operations owners and researchers coordinating multi-step work across agent sessions.

## About this skill

Once a workflow spans several tasks, a new session needs a reliable record of what ran and what can happen next. The helper checks dependencies, task state, capabilities, approval and call limits. The host carries out authorized work and reports durable events. The saved state supports a controlled restart.

### Use cases

Resume a multi-step evidence review, coordinate a handoff or check whether a step is permitted to run.

### Tools and compatibility

Requires a connected agent supporting Agensi skills. Python 3.11+ is needed to run the deterministic helper. Deterministic helper verified with isolated local Python. Codex skill discovery is covered separately for the source catalogue. Live Codex invocation, Claude Code, Cursor and managed Agensi execution remain unverified for this product.

No managed tool is required.

### Permissions, hosts and files

No network access required by the helper. Read supplied plan and event records. Any persistent checkpoint requires host permission for the destination you choose.

## See it in action

**Example request** “Resume this two-step plan. Claim verification succeeded. A memo depends on it. Limit the work to two calls.”

**Observed local result** The local helper replayed the verification event and returned `memo` as the next ready task. The prior task stayed complete, one call remained, and the checkpoint carried its plan binding. This makes the work resumable while keeping the task record and remaining budget visible.

**Local output excerpt**

```json
{
  "status": "ready",
  "ready_ids": [
    "memo"
  ],
  "states": {
    "verify": "succeeded",
    "memo": "ready"
  },
  "calls_used": 1,
  "calls_remaining": 1
}
```

## Known limitations

The tracker does not execute external actions. Approval records and execution outcomes are supplied by the host and must reflect the actual authorized run.

## Troubleshooting

If a checkpoint fails its plan binding, reopen the original plan. Record events in dependency order and keep the remaining budget visible. Contact the creator in Agensi with the version, a redacted input, the workflow step and the returned error.

## FAQ

Can I resume with a different set of tools? Completed events can be replayed, and pending work depends on the new host’s actual capabilities and approvals.

## Changelog

1.0.0 · Adds a standalone checkpointed route planner with admission and approval checks.
