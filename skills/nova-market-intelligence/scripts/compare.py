from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import date
from urllib.parse import urlsplit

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


def day(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        reject(f"{field} must be an ISO date (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError:
        reject(f"{field} must be a valid calendar date")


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


def evidence_index(value):
    records = {}
    for raw in sequence(value, "records"):
        record = object_value(raw, "record")
        record_id = identifier(record.get("id"), "record.id")
        if record_id in records:
            reject("Evidence IDs must be unique")
        url = string(record.get("url"), "record.url", 2048)
        if re.search(r"[\s<>\\]", url):
            reject("record.url contains invalid characters")
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None:
            reject("record.url must be an HTTP(S) source URL without credentials")
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            reject("record.url port is invalid")
        retrieved = day(record.get("retrieved_at"), "record.retrieved_at")
        result = {
            "id": record_id,
            "url": url,
            "title": string(record.get("title"), "record.title", 300),
            "excerpt": string(record.get("excerpt"), "record.excerpt", 4000),
            "retrieved_at": str(retrieved),
            "source_type": choice(record.get("source_type"), "record.source_type", ("primary", "secondary")),
        }
        if "published_at" in record:
            published = day(record["published_at"], "record.published_at")
            if published > retrieved:
                reject("Publication date cannot follow retrieval date")
            result["published_at"] = str(published)
        records[record_id] = result
    return records


def execute(payload):
    records = evidence_index(payload.get("records"))
    as_of = day(payload.get("as_of"), "as_of")
    if any(day(record["retrieved_at"], "record.retrieved_at") > as_of for record in records.values()):
        reject("Evidence retrieval date cannot follow as_of")
    groups = defaultdict(list)
    seen = set()
    for raw in sequence(payload.get("entries"), "entries", 200):
        entry = object_value(raw, "entry")
        company = string(entry.get("company"), "entry.company", 200)
        metric = string(entry.get("metric"), "entry.metric", 120)
        unit = string(entry.get("unit"), "entry.unit", 80)
        value = entry.get("value")
        if isinstance(value, str):
            value = string(value, "entry.value", 600)
        elif type(value) not in (int, float) or not -1e18 <= value <= 1e18:
            reject("entry.value must be text or a finite number within ±10^18")
        evidence_id = identifier(entry.get("evidence_id"), "entry.evidence_id")
        if evidence_id not in records:
            reject("Comparison requires provided evidence")
        basis = string(entry["basis"], "entry.basis", 120) if "basis" in entry else ""
        key = (company.casefold(), metric.casefold(), unit, basis.casefold())
        if key in seen:
            reject("Reconcile duplicate company/metric/unit/basis entries before comparing")
        seen.add(key)
        item = {"company": company, "metric": metric, "value": value, "unit": unit, "evidence_id": evidence_id}
        if basis:
            item["basis"] = basis
        if "status" in entry:
            item["status"] = choice(entry["status"], "entry.status", ("observed", "estimate", "interpretation"))
        groups[metric, unit, basis].append(item)
    comparisons = []
    for (metric, unit, basis), entries in sorted(groups.items()):
        group = {
            "metric": metric, "unit": unit,
            "entries": sorted(entries, key=lambda item: item["company"].casefold()),
        }
        if basis:
            group["basis"] = basis
        comparisons.append(group)
    return {"as_of": str(as_of), "comparisons": comparisons}


if __name__ == "__main__":
    raise SystemExit(main())
