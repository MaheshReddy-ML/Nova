from __future__ import annotations

import json
import re
import sys
from datetime import date
from hashlib import sha256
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


def business_domain(value):
    domain = string(value, "domain", 253).lower().removesuffix(".")
    domain = domain.encode("idna").decode("ascii")
    labels = domain.split(".")
    if len(labels) < 2 or not labels[-1][0:1].isalpha() or any(
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels
    ):
        reject("domain must be a business hostname without a path or scheme")
    if len(domain) > 253:
        reject("domain must fit a DNS hostname")
    return domain


def line(value, field, limit):
    return " ".join(string(value, field, limit).split())


def execute(payload):
    records = evidence_index(payload.get("records"))
    lead = object_value(payload.get("lead"), "lead")
    company = line(lead.get("company"), "lead.company", 120)
    domain = business_domain(lead.get("domain"))
    sender = line(payload.get("sender"), "sender", 100)
    offer = line(payload.get("offer"), "offer", 500)
    action = line(payload.get("call_to_action"), "call_to_action", 240)
    stage = choice(payload.get("stage", "first"), "stage", ("first", "follow-up"))
    tone = choice(payload.get("tone", "direct"), "tone", ("direct", "consultative"))
    observation = object_value(payload.get("observation"), "observation")
    evidence_id = identifier(observation.get("evidence_id"), "observation.evidence_id")
    text = string(observation.get("text"), "observation.text", 300)
    if evidence_id not in records or text not in records[evidence_id]["excerpt"]:
        reject("Observation must quote its provided evidence excerpt")
    history = unique_strings(payload.get("sent_keys", []), "sent_keys")
    key = sha256(dump([sender.casefold(), domain, stage]).encode("utf-8")).hexdigest()
    if key in history:
        return {"key": key, "status": "duplicate", "subject": "", "body": "", "evidence_ids": [evidence_id]}

    if stage == "follow-up":
        subject = f"Following up with {company}"
        opener = "I’m following up on my earlier note."
    else:
        subject = f"A question for {company}"
        opener = "I’m reaching out with a specific observation."
    excerpt = " ".join(text.split())
    bridge = "It made me wonder whether this would be useful." if tone == "consultative" else ""
    paragraphs = [f"Hello {company} team,", f"{opener} Your public material states: “{excerpt}”"]
    if bridge:
        paragraphs.append(bridge)
    paragraphs.extend((offer, action, sender))
    return {
        "key": key, "status": "draft", "subject": subject,
        "body": "\n\n".join(paragraphs), "evidence_ids": [evidence_id],
    }


if __name__ == "__main__":
    raise SystemExit(main())
