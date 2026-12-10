from __future__ import annotations

import json
import re
import sys
from hashlib import sha256

MAX_INPUT = 2_097_152


class InputError(ValueError):
    pass


def reject(message):
    raise InputError(message)


def object_value(value, field):
    if not isinstance(value, dict):
        reject(f"{field} must be an object")
    return value


def sequence(value, field, limit=500):
    if not isinstance(value, list) or len(value) > limit:
        reject(f"{field} must be an array of at most {limit} items")
    return value


def string(value, field, limit=1000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        reject(f"{field} must be non-empty text of at most {limit} characters")
    if any(ord(char) < 32 and char not in "\n\r\t" or 0xD800 <= ord(char) <= 0xDFFF for char in value):
        reject(f"{field} contains invalid characters")
    return value.strip()


def identifier(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value):
        reject(f"{field} must be an identifier (letters, digits, dots, underscores or hyphens)")
    return value


def integer(value, field, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        reject(f"{field} must be an integer from {minimum} to {maximum}")
    return value


def choice(value, field, options):
    if not isinstance(value, str) or value not in options:
        reject(f"{field} must be one of {', '.join(options)}")
    return value


def unique_strings(value, field, limit=500):
    items = [identifier(item, field) for item in sequence(value, field, limit)]
    if len(set(items)) != len(items):
        reject(f"{field} must have unique identifiers")
    return items


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            reject("JSON keys must be unique")
        result[key] = value
    return result


def strict_loads(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=lambda _: reject("Non-finite JSON number"))


def dump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            reject("Input exceeds 2 MiB")
        payload = object_value(strict_loads(raw), "input")
        integer(payload.get("version"), "version", 1, 1)
        result = dump({"version": 1, **execute(payload)})
    except (ValueError, RecursionError) as error:
        # Validation messages are constructed from field names, never input values.
        message = str(error) if isinstance(error, InputError) else "Invalid or deeply nested JSON"
        result = dump({"error": {"code": "invalid_input", "message": message}})
        sys.stdout.buffer.write(result.encode("utf-8") + b"\n")
        return 2
    sys.stdout.buffer.write(result.encode("utf-8") + b"\n")
    return 0


def plan_tasks(raw):
    tasks = {}
    for item in sequence(raw, "tasks", 100):
        task = object_value(item, "task")
        task_id = identifier(task.get("id"), "task.id")
        if task_id in tasks:
            reject("Task IDs must be unique")
        requires_approval = task.get("requires_approval", False)
        if type(requires_approval) is not bool:
            reject("task.requires_approval must be a boolean")
        tasks[task_id] = {
            "description": string(task.get("description"), "task.description"),
            "capability": identifier(task.get("capability"), "task.capability"),
            "depends_on": unique_strings(task.get("depends_on"), "task.depends_on", 100),
            "requires_approval": requires_approval,
            "max_attempts": integer(task.get("max_attempts", 1), "task.max_attempts", 1, 3),
        }
    if not tasks:
        reject("At least one task is required")
    resolved: set[str] = set()
    while len(resolved) < len(tasks):
        available = {
            task_id for task_id, task in tasks.items()
            if task_id not in resolved and set(task["depends_on"]) <= resolved
        }
        if not available:
            reject("Tasks contain a dependency cycle or unknown dependency")
        resolved.update(available)
    return tasks


def approval_index(raw, tasks):
    approvals = {}
    for item in sequence(raw, "approvals", 100):
        approval = object_value(item, "approval")
        task_id = identifier(approval.get("task_id"), "approval.task_id")
        if task_id not in tasks or task_id in approvals or not tasks[task_id]["requires_approval"]:
            reject("Approvals must reference unique tasks that require approval")
        approvals[task_id] = choice(approval.get("decision"), "approval.decision", ("approved", "denied"))
    return approvals


def progress_state(task_id, tasks, history):
    task = tasks[task_id]
    attempts = history[task_id]
    if attempts and attempts[-1] == "succeeded":
        return "succeeded"
    if len(attempts) >= task["max_attempts"] or attempts and attempts[-1] == "terminal_error":
        return "failed"
    if any(not history[dependency] or history[dependency][-1] != "succeeded" for dependency in task["depends_on"]):
        return "pending"
    return "ready"


def state(task_id, tasks, capabilities, approvals, history):
    task_state = progress_state(task_id, tasks, history)
    if task_state != "ready":
        return task_state
    task = tasks[task_id]
    if task["capability"] not in capabilities:
        return "unavailable"
    if task["requires_approval"] and approvals.get(task_id) != "approved":
        return "denied" if approvals.get(task_id) == "denied" else "approval_required"
    return "ready"


def read_event(raw):
    event = object_value(raw, "event")
    task_id = identifier(event.get("task_id"), "event.task_id")
    outcome = choice(event.get("status"), "event.status", ("succeeded", "retryable_error", "terminal_error"))
    entry = {"task_id": task_id, "status": outcome}
    if "artifact" in event:
        entry["artifact"] = string(event["artifact"], "event.artifact", 300)
    return entry


def execute(payload):
    tasks = plan_tasks(payload.get("tasks"))
    capabilities = unique_strings(payload.get("capabilities"), "capabilities", 100)
    approvals = approval_index(payload.get("approvals", []), tasks)
    max_calls = integer(payload.get("max_calls"), "max_calls", 1, 100)
    checkpoint = object_value(payload.get("checkpoint", {"version": 1, "events": []}), "checkpoint")
    integer(checkpoint.get("version"), "checkpoint.version", 1, 1)
    plan_id = sha256(dump(tasks).encode("utf-8")).hexdigest()
    if "plan_id" in checkpoint and checkpoint["plan_id"] != plan_id:
        reject("Checkpoint belongs to a different plan")
    history: dict[str, list[str]] = {task_id: [] for task_id in tasks}
    events = []
    for raw in sequence(checkpoint.get("events"), "checkpoint.events", max_calls):
        entry = read_event(raw)
        task_id = entry["task_id"]
        if task_id not in tasks or progress_state(task_id, tasks, history) != "ready":
            reject("Checkpoint event is inconsistent with dependencies or attempts")
        if tasks[task_id]["requires_approval"]:
            if checkpoint.get("plan_id") != plan_id or raw.get("approval_recorded") is not True:
                reject("Approved task requires a plan-bound checkpoint from the host")
            entry["approval_recorded"] = True
        history[task_id].append(entry["status"])
        events.append(entry)

    if "event" in payload:
        entry = read_event(payload["event"])
        task_id = entry["task_id"]
        if len(events) >= max_calls:
            reject("Call budget is exhausted")
        if task_id not in tasks or state(task_id, tasks, capabilities, approvals, history) != "ready":
            reject("New event must match a ready task with required capability and approval")
        if tasks[task_id]["requires_approval"]:
            entry["approval_recorded"] = True
        history[task_id].append(entry["status"])
        events.append(entry)

    states = {task_id: state(task_id, tasks, capabilities, approvals, history) for task_id in tasks}
    remaining = max_calls - len(events)
    ready = [task_id for task_id, task_state in states.items() if task_state == "ready"][:remaining]
    if all(task_state == "succeeded" for task_state in states.values()):
        status = "complete"
    elif not remaining:
        status = "budget_exhausted"
    else:
        status = "ready" if ready else "blocked"
    return {
        "status": status,
        "ready_ids": ready,
        "states": states,
        "calls_used": len(events),
        "calls_remaining": remaining,
        "checkpoint": {"version": 1, "plan_id": plan_id, "events": events},
    }


if __name__ == "__main__":
    raise SystemExit(main())
