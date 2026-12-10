from __future__ import annotations

import csv
import heapq
import json
import re
import sys
from io import StringIO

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


def json_segments(node, pointer="", depth=0):
    if depth > 64 or len(pointer) > 1000:
        reject("JSON location exceeds 64 levels or 1000 characters")
    if isinstance(node, dict):
        for key, value in node.items():
            if key:
                string(key, "JSON key", 1000)
            escaped = key.replace("~", "~0").replace("/", "~1")
            yield from json_segments(value, f"{pointer}/{escaped}", depth + 1)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from json_segments(value, f"{pointer}/{index}", depth + 1)
    else:
        yield pointer, node if isinstance(node, str) else dump(node)


def locate(content, kind):
    if kind == "json":
        yield from json_segments(strict_loads(content))
    elif kind == "csv":
        reader = csv.reader(StringIO(content, newline=""), strict=True)
        row_start = 1
        try:
            for cells in reader:
                location = str(row_start) if row_start == reader.line_num else f"{row_start}-{reader.line_num}"
                yield location, " | ".join(cells)
                row_start = reader.line_num + 1
        except csv.Error:
            reject("CSV document has an invalid row")
    else:
        yield from ((str(number), line) for number, line in enumerate(content.splitlines(), 1))


def execute(payload):
    query = string(payload.get("query"), "query", 600)
    query_terms = set(re.findall(r"[^\W_]+", query.casefold()))
    if not query_terms:
        reject("query must contain at least one searchable word")
    limit = integer(payload.get("max_matches", 12), "max_matches", 1, 50)
    seen, unsupported, unmatched = set(), [], []
    matches: list[tuple[int, int, dict[str, str | bool]]] = []
    total_matches = 0
    for raw in sequence(payload.get("documents"), "documents", 24):
        document = object_value(raw, "document")
        document_id = identifier(document.get("id"), "document.id")
        if document_id in seen:
            reject("Document IDs must be unique")
        seen.add(document_id)
        string(document.get("title"), "document.title", 300)
        kind = identifier(document.get("format"), "document.format")
        if kind not in {"text", "markdown", "csv", "json"}:
            unsupported.append(document_id)
            continue
        content = document.get("content")
        if content == "":
            unmatched.append(document_id)
            continue
        content = string(content, "document.content", 100_000) if kind == "json" else document_text(content)
        found = False
        for location, text in locate(content, kind):
            if text.strip():
                string(text, "document segment", 100_000)
            searchable = f"{location} {text}" if kind == "json" else text
            words = set(re.findall(r"[^\W_]+", searchable.casefold()))
            relevance = len(query_terms & words)
            if relevance:
                found = True
                total_matches += 1
                hit = (relevance, -total_matches, {
                    "document_id": document_id, "format": kind, "location": location,
                    "text": text[:2000], "truncated": len(text) > 2000,
                })
                if len(matches) < limit:
                    heapq.heappush(matches, hit)
                elif hit[:2] > matches[0][:2]:
                    heapq.heapreplace(matches, hit)
        if not found:
            unmatched.append(document_id)
    return {
        "matches": [match for _, _, match in sorted(matches, reverse=True)],
        "unsupported_ids": unsupported,
        "unmatched_ids": unmatched,
        "omitted_matches": total_matches - len(matches),
    }


def document_text(value):
    if isinstance(value, str) and not value.strip() and len(value) <= 100_000:
        if not any(ord(char) < 32 and char not in "\r\n\t" for char in value):
            return value
    string(value, "document.content", 100_000)
    return value


if __name__ == "__main__":
    raise SystemExit(main())
