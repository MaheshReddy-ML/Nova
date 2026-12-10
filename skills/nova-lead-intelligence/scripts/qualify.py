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


def prepare_contact(value, domain, records):
    contact = object_value(value, "contact")
    email = string(contact.get("email"), "contact.email", 254).lower()
    evidence_id = identifier(contact.get("evidence_id"), "contact.evidence_id")
    if evidence_id not in records:
        reject("Contact requires provided evidence")
    local_part, separator, host = email.rpartition("@")
    local_pattern = r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    if not separator or len(local_part) > 64 or not re.fullmatch(local_pattern, local_part):
        reject("Contact must have a syntax-valid work address")
    if host != domain and not host.endswith("." + domain):
        reject("Contact must use the supplied business domain or its subdomain")
    excerpt = records[evidence_id]["excerpt"].casefold()
    if not re.search(r"(?<![\w.+@-])" + re.escape(email) + r"(?![\w@-]|\.[\w-])", excerpt):
        reject("The work address must appear in its referenced excerpt")
    return {
        "name": string(contact.get("name"), "contact.name", 120),
        "role": string(contact.get("role"), "contact.role", 120),
        "email": email,
        "evidence_id": evidence_id,
        "verification": "present_in_supplied_evidence",
    }


def execute(payload):
    records = evidence_index(payload.get("records"))
    criteria = {}
    for raw in sequence(payload.get("criteria"), "criteria", 30):
        criterion = object_value(raw, "criterion")
        criterion_id = identifier(criterion.get("id"), "criterion.id")
        if criterion_id in criteria:
            reject("Criterion IDs must be unique")
        criteria[criterion_id] = integer(criterion.get("weight"), "criterion.weight", 1, 100)
    if not criteria:
        reject("At least one weighted criterion is required")
    total = sum(criteria.values())
    leads: dict[str, dict] = {}
    duplicates: set[str] = set()
    for raw in sequence(payload.get("leads"), "leads", 300):
        lead = object_value(raw, "lead")
        domain = business_domain(lead.get("domain"))
        evidence_id = identifier(lead.get("evidence_id"), "lead.evidence_id")
        ids = unique_strings(lead.get("criteria_ids"), "lead.criteria_ids", 30)
        if evidence_id not in records or any(criterion_id not in criteria for criterion_id in ids):
            reject("Lead refers to unknown evidence or criteria")
        score = round(100 * sum(criteria[criterion_id] for criterion_id in ids) / total, 2)
        candidate = {
            "company": string(lead.get("company"), "lead.company", 200), "domain": domain,
            "evidence_id": evidence_id, "criteria_ids": ids, "score": score,
        }
        if "contact" in lead:
            candidate["contact"] = prepare_contact(lead["contact"], domain, records)
        if domain in leads:
            duplicates.add(domain)
            if (score, "contact" in candidate) <= (leads[domain]["score"], "contact" in leads[domain]):
                continue
        leads[domain] = candidate
    return {
        "leads": sorted(leads.values(), key=lambda lead: (-lead["score"], lead["domain"])),
        "duplicates": sorted(duplicates),
    }


if __name__ == "__main__":
    raise SystemExit(main())
