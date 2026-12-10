from __future__ import annotations

import json
import re
import sys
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


def citations(value, records, field="evidence_ids"):
    ids = unique_strings(value, field, 25)
    if not ids or any(record_id not in records for record_id in ids):
        reject(f"{field} must reference at least one provided evidence record")
    return ids


def markdown(value):
    # Escape customer-supplied text so it cannot introduce links or HTML in the report.
    return re.sub(r"([\\`*_{}\[\]()<>#!|~&])", r"\\\1", " ".join(value.split()))


def execute(payload):
    records = evidence_index(payload.get("records"))
    title = string(payload.get("title"), "title", 160)
    kind = choice(payload.get("kind"), "kind", ("summary", "memo", "risk-register"))
    headings = {"summary": "Executive summary", "memo": "Decision memo", "risk-register": "Risk register"}
    lines = [f"# {markdown(title)}", "", f"## {headings[kind]}"]
    items, sources = [], {}
    for raw in sequence(payload.get("items"), "items", 50):
        item = object_value(raw, "item")
        label = string(item.get("label"), "item.label", 160)
        text = string(item.get("text"), "item.text", 2800)
        ids = citations(item.get("evidence_ids"), records, "item.evidence_ids")
        entry = {"label": label, "text": text, "evidence_ids": ids}
        for record_id in ids:
            record = records[record_id]
            sources[record_id] = {key: record[key] for key in ("id", "title", "url")}
        references = " ".join(f"[{record_id}][evidence-{record_id}]" for record_id in ids)
        lines.extend(("", f"### {markdown(label)}", "", f"{markdown(text)} {references}"))
        if "uncertainty" in item:
            uncertainty = string(item["uncertainty"], "item.uncertainty", 600)
            entry["uncertainty"] = uncertainty
            lines.extend(("", f"**Uncertainty** {markdown(uncertainty)}"))
        if kind == "risk-register":
            likelihood = integer(item.get("likelihood"), "item.likelihood", 1, 5)
            impact = integer(item.get("impact"), "item.impact", 1, 5)
            entry.update(likelihood=likelihood, impact=impact, rating=likelihood * impact)
            lines.extend(("", f"Likelihood {likelihood}/5 · Impact {impact}/5 · Rating {likelihood * impact}/25"))
        items.append(entry)
    if not items:
        reject("A report needs at least one cited item")
    lines.extend(("", "## Sources", ""))
    for record_id, source in sources.items():
        lines.append(f"- [{markdown(source['title'])}][evidence-{record_id}]")
    lines.append("")
    for record_id, source in sources.items():
        lines.append(f"[evidence-{record_id}]: <{source['url']}>")
    return {"title": title, "kind": kind, "items": items, "sources": list(sources.values()), "markdown": "\n".join(lines) + "\n"}


if __name__ == "__main__":
    raise SystemExit(main())
