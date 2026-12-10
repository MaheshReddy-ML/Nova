"""Select and summarize supplied context blocks using lexical overlap."""

import json
import re
import sys
from urllib.parse import urlsplit

MAX_BYTES = 1_048_576
MAX_BLOCKS = 200
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
WORD = re.compile(r"[^\W_]+")
SENTENCE = re.compile(r"(?<=[.!?])\s+|\r?\n+")


class InputError(ValueError):
    pass


def text(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise InputError(f"{label} must be nonempty text of at most {limit} characters")
    if any((ord(char) < 32 and char not in "\n\r\t") or 0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise InputError(f"{label} contains invalid characters")
    return value


def words(value):
    return WORD.findall(value.casefold())


def source_url(value):
    parsed = urlsplit(text(value, "block.source", 2048))
    if (
        parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
        or re.search(r"[\s<>\\]", value) or (parsed.port is not None and not 1 <= parsed.port <= 65535)
    ):
        raise InputError("block.source must be an HTTP(S) URL without credentials")
    return value


def identifier(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise InputError(f"{label} must be an identifier")
    return value


def blocks_by_id(blocks):
    if not isinstance(blocks, list) or len(blocks) > MAX_BLOCKS:
        raise InputError(f"blocks must be an array of at most {MAX_BLOCKS} items")
    indexed = {}
    for block in blocks:
        if not isinstance(block, dict):
            raise InputError("Each block must be an object")
        block_id = identifier(block.get("id"), "block.id")
        if block_id in indexed:
            raise InputError("Block IDs must be unique")
        record = {"id": block_id, "text": text(block.get("text"), "block.text", 8000)}
        if "source" in block:
            record["source"] = source_url(block["source"])
        indexed[block_id] = record
    return indexed


def pin_ids(values, blocks, limit):
    if not isinstance(values, list) or len(values) > limit:
        raise InputError("keep_ids must fit inside max_blocks")
    result = [identifier(value, "keep_ids") for value in values]
    if len(set(result)) != len(result) or not blocks.keys() >= set(result):
        raise InputError("keep_ids must contain unique supplied IDs")
    return result


def compact(payload):
    if not isinstance(payload, dict) or type(payload.get("version")) is not int or payload["version"] != 1:
        raise InputError("version must be the integer 1")
    query = set(words(text(payload.get("query"), "query", 1000)))
    if not query:
        raise InputError("query must contain a searchable word")
    limit = payload.get("max_blocks", 8)
    if type(limit) is not int or not 1 <= limit <= MAX_BLOCKS:
        raise InputError(f"max_blocks must be an integer from 1 to {MAX_BLOCKS}")
    blocks = blocks_by_id(payload.get("blocks"))
    pins = pin_ids(payload.get("keep_ids", []), blocks, limit)

    canonical: dict[tuple[str | None, str], str] = {}
    duplicates, scores = [], {}
    for block_id in dict.fromkeys([*pins, *blocks]):
        record = blocks[block_id]
        key = (record.get("source"), " ".join(record["text"].casefold().split()))
        if key in canonical and block_id not in pins:
            duplicates.append({"id": block_id, "kept_id": canonical[key]})
            continue
        canonical.setdefault(key, block_id)
        scores[block_id] = len(query.intersection(words(record["text"])))

    ranked = sorted(
        (block_id for block_id in scores if block_id not in pins),
        key=lambda block_id: scores[block_id],
        reverse=True,
    )
    selected_ids = [*pins, *ranked[:limit - len(pins)]]
    selected = []
    for block_id in selected_ids:
        block = blocks[block_id]
        sentences = [part.strip() for part in SENTENCE.split(block["text"]) if part.strip()]
        excerpt = max(sentences, key=lambda part: len(query.intersection(words(part))))
        selected.append({**block, "match_count": scores[block_id], "summary": excerpt})

    return {
        "version": 1,
        "blocks": selected,
        "duplicates": duplicates,
        "omitted_ids": [block_id for block_id in scores if block_id not in selected_ids],
        "metrics": {
            "input_bytes": sum(len(block["text"].encode("utf-8")) for block in blocks.values()),
            "selected_bytes": sum(len(block["text"].encode("utf-8")) for block in selected),
            "input_words": sum(len(block["text"].split()) for block in blocks.values()),
            "selected_words": sum(len(block["text"].split()) for block in selected),
        },
    }


def unique_pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InputError("JSON keys must be unique")
    return result


def nonfinite(_):
    raise InputError("JSON must use finite numbers")


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise InputError("Input exceeds 1 MiB")
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs, parse_constant=nonfinite)
        outcome = compact(request)
        status = 0
    except (ValueError, RecursionError) as exc:
        message = str(exc) if isinstance(exc, InputError) else "Invalid UTF-8 JSON or source URL"
        outcome = {"error": {"code": "invalid_input", "message": message}}
        status = 2
    sys.stdout.buffer.write(json.dumps(outcome, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
