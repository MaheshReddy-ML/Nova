"""Map staged research questions to reviewed source passages."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from graphlib import CycleError, TopologicalSorter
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


def freshness(payload, records):
    as_of = day(payload.get("as_of"), "as_of")
    allowed_age = payload.get("max_age_days")
    if allowed_age is not None:
        integer(allowed_age, "max_age_days", 0, 36500)
    stale, undated = set(), set()
    for record in records.values():
        if day(record["retrieved_at"], "record.retrieved_at") > as_of:
            reject("Evidence retrieval date cannot follow as_of")
        published = record.get("published_at")
        if published is None:
            undated.add(record["id"])
        elif allowed_age is not None and (as_of - day(published, "record.published_at")).days > allowed_age:
            stale.add(record["id"])
    return as_of, stale, undated

def index_questions(raw):
    questions = {}
    for item in sequence(raw, "questions", 40):
        question = object_value(item, "question")
        key = identifier(question.get("id"), "question.id")
        if key in questions:
            reject("Question IDs must be unique")
        dependencies = [
            identifier(value, "question.depends_on")
            for value in sequence(question.get("depends_on", []), "question.depends_on", 39)
        ]
        if len(set(dependencies)) != len(dependencies):
            reject("Question dependency IDs must be unique")
        questions[key] = {
            "id": key,
            "question": string(question.get("question"), "question.question"),
            "depends_on": dependencies,
        }
    if not questions:
        reject("At least one research question is required")
    if any(not questions.keys() >= set(question["depends_on"]) for question in questions.values()):
        reject("Question dependency must reference a supplied ID")
    try:
        ordered = TopologicalSorter({key: question["depends_on"] for key, question in questions.items()})
        return [questions[key] for key in ordered.static_order()]
    except CycleError:
        reject("Question dependencies contain a cycle")


def link_findings(value, questions, records, stale, undated, require_date):
    result: dict[str, list[dict[str, str]]] = {question["id"]: [] for question in questions}
    seen = set()
    for raw in sequence(value, "findings", 350):
        finding = object_value(raw, "finding")
        question_id = identifier(finding.get("question_id"), "finding.question_id")
        evidence_id = identifier(finding.get("evidence_id"), "finding.evidence_id")
        relation = choice(finding.get("relation"), "finding.relation", ("supports", "contradicts", "partial"))
        quote = string(finding.get("quote"), "finding.quote", 4000)
        record = records.get(evidence_id)
        if question_id not in result or record is None or quote not in record["excerpt"]:
            reject("Finding must reference a supplied question and exact evidence quote")
        key = (question_id, evidence_id, relation, quote)
        if key in seen:
            reject("Findings must be unique")
        seen.add(key)
        age = "eligible"
        if evidence_id in stale:
            age = "stale"
        elif require_date and evidence_id in undated:
            age = "undated"
        result[question_id].append({
            "evidence_id": evidence_id, "relation": relation, "quote": quote,
            "source_type": record["source_type"], "freshness": age,
        })
    return result


def status_of(findings):
    relations = {finding["relation"] for finding in findings if finding["freshness"] == "eligible"}
    if {"supports", "contradicts"} <= relations:
        return "conflict"
    if "supports" in relations:
        return "supported"
    if "contradicts" in relations:
        return "contradicted"
    return "partial" if relations else "gap"


def execute(payload):
    query = string(payload.get("query"), "query")
    questions = index_questions(payload.get("questions"))
    records = evidence_index(payload.get("records"))
    as_of, stale, undated = freshness(payload, records)
    findings = link_findings(payload.get("findings"), questions, records, stale, undated,
                             payload.get("max_age_days") is not None)
    unresolved_ids: set[str] = set()
    for question in questions:
        links = findings[question["id"]]
        links.sort(key=lambda item: (item["freshness"] != "eligible", item["source_type"] != "primary"))
        unresolved = [key for key in question["depends_on"] if key in unresolved_ids]
        status = status_of(links)
        if unresolved or status in {"gap", "partial", "conflict"}:
            unresolved_ids.add(question["id"])
        question.update(status=status, findings=links, unresolved_dependencies=unresolved)
    return {
        "query": query, "as_of": str(as_of), "questions": questions,
        "unresolved_ids": [item["id"] for item in questions if item["id"] in unresolved_ids],
        "stale_ids": sorted(stale), "undated_ids": sorted(undated),
    }


if __name__ == "__main__":
    raise SystemExit(main())
