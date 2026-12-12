#!/usr/bin/env python3
"""Verify or restore this complete logical scientific edition from public storage.

This performs byte restoration only. It does not run scientific instruments or
award a new scientific judgment. Restore before using original JSON schemas,
Python instruments, patches, or identity-dependent historical consumers.
"""

import argparse
import ast
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def safe(relative):
    part = PurePosixPath(relative)
    if (not relative or part.is_absolute() or "\\" in relative
            or any(x in ("", ".", "..") for x in part.parts)
            or any(ord(x) < 32 for x in relative)):
        raise ValueError("Unsafe member path: " + relative)
    target = ROOT / relative
    for node in (target, *target.parents):
        if node == ROOT.parent:
            break
        if node.is_symlink():
            raise ValueError("Symlink in member path: " + relative)
    if not target.is_file():
        raise ValueError("Missing regular member: " + relative)
    return target


def identity(data):
    return {"bytes": len(data), "sha256": sha(data), "git_blob_sha1": blob(data)}


def check(data, expected, label):
    actual = identity(data)
    for key in ("bytes", "sha256", "git_blob_sha1"):
        if key in expected and actual[key] != expected[key]:
            raise ValueError(label + " has a different " + key)
    return data


def unique_rows(rows, key, label):
    result = {}
    for row in rows:
        name = row[key]
        if name in result:
            raise ValueError("Duplicate " + label + ": " + name)
        result[name] = row
    return result


def pointer(value, expression):
    if expression == "":
        return value
    if not expression.startswith("/"):
        raise ValueError("Invalid JSON array pointer")
    for raw in expression[1:].split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def csv_rows(data):
    return list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))


def verify_text_view(name, logical, row):
    view = safe(name).read_bytes()
    descriptor_bytes = safe(row["descriptor_path"]).read_bytes()
    check(descriptor_bytes, row["descriptor"], "text descriptor " + name)
    descriptor = json.loads(descriptor_bytes)
    if descriptor["schema"] != "scientific-text-storage-view/1":
        raise ValueError("Unknown text-view descriptor schema")
    if descriptor["logical_path"] != name:
        raise ValueError("Text descriptor changed logical path")
    check(view, descriptor["reading_view"], "reading view " + name)
    check(logical, descriptor["logical"], "logical text " + name)
    kind = descriptor["representation"]
    if kind in ("complete-markdown-reading-view", "python-reading-view"):
        start = descriptor["body_start_marker"].encode()
        end = descriptor["body_end_marker"].encode()
        if view.count(start) != 1 or view.count(end) != 1:
            raise ValueError("Ambiguous body markers in " + name)
        before, rest = view.split(start, 1)
        body, after = rest.split(end, 1)
        if not before or after.strip():
            raise ValueError("Unexpected reading-view framing in " + name)
        check(body, descriptor["body"], "reading body " + name)
        if kind == "python-reading-view":
            removed = descriptor["removed_eof_lf_bytes"]
            if not isinstance(removed, int) or removed < 0 or logical != body + b"\n" * removed:
                raise ValueError("Python view differs beyond declared EOF blank lines")
            if ast.dump(ast.parse(logical.decode()), include_attributes=False) != ast.dump(ast.parse(body.decode()), include_attributes=False):
                raise ValueError("Python syntax tree changed")
    elif kind == "csv-cell-preserving-reading-view":
        if csv_rows(logical) != csv_rows(view):
            raise ValueError("CSV cells differ in " + name)
    elif kind == "escaped-line-reading-view":
        data = json.loads(view)
        if data["schema"] != "scientific-escaped-line-reading-view/1":
            raise ValueError("Unknown escaped-line view")
        if "".join(data["lines"]).encode("utf-8") != logical:
            raise ValueError("Escaped lines do not recover " + name)
    else:
        raise ValueError("Unknown reading-view representation: " + kind)


def decode(name, expected, json_files, text_files):
    if name in json_files:
        row = json_files[name]
        index_bytes = safe(name).read_bytes()
        check(index_bytes, row["storage_index"], "storage index " + name)
        index = json.loads(index_bytes)
        if index["schema"] != "scientific-json-storage-index/1" or index["logical_path"] != name:
            raise ValueError("JSON index schema or logical path changed")
        payload_name = (PurePosixPath(name).parent / index["payload"]["href"]).as_posix()
        if payload_name != row["payload_path"]:
            raise ValueError("JSON payload path changed")
        stored = check(safe(payload_name).read_bytes(), row["stored"], "stored JSON " + name)
        check(stored, index["payload"], "index payload " + name)
        logical = check(gzip.decompress(stored), index["payload"]["uncompressed"], "decoded JSON " + name)
        data = json.loads(logical)
        if isinstance(data, dict):
            for key, value in index["original_metadata"].items():
                if key not in data or data[key] != value:
                    raise ValueError("Original metadata projection differs in " + name)
        elif index["original_metadata"]:
            raise ValueError("Root-list index has fabricated metadata")
        for records in index["record_arrays"]:
            values = pointer(data, records["array"])
            if not isinstance(values, list) or len(values) != records["count"]:
                raise ValueError("Measured JSON row population differs in " + name)
    elif name in text_files:
        row = text_files[name]
        stored = check(safe(row["payload_path"]).read_bytes(), row["stored"], "stored text " + name)
        logical = check(gzip.decompress(stored), row["logical"], "decoded text " + name)
        logical.decode("utf-8")
        verify_text_view(name, logical, row)
    else:
        logical = safe(name).read_bytes()
    return check(logical, expected, "logical member " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--output", type=Path, help="New directory outside this physical edition")
    args = parser.parse_args()
    out = args.output.resolve() if args.output is not None else None
    if out is not None and (out.exists() or out == ROOT or ROOT in out.parents):
        raise ValueError("Output must be a new directory outside the physical edition")

    physical_bytes = safe("STORED-MANIFEST.json").read_bytes()
    physical = json.loads(physical_bytes)
    if physical["schema"] != "IMKE-S-physical-storage-manifest/2":
        raise ValueError("Unknown physical manifest schema")
    physical_rows = unique_rows(physical["files"], "path", "physical member")
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
    if actual != set(physical_rows) | {"STORED-MANIFEST.json"}:
        raise ValueError("Physical member population differs from manifest")
    for name, row in physical_rows.items():
        check(safe(name).read_bytes(), row, "physical member " + name)

    correspondence = json.loads(safe("STORAGE-CORRESPONDENCE.json").read_bytes())
    if correspondence["schema"] != "IMKE-logical-physical-correspondence/2":
        raise ValueError("Unknown storage correspondence schema")
    manifest_bytes = safe("PUBLIC-MANIFEST.json").read_bytes()
    if sha(manifest_bytes) != correspondence["logical_manifest_sha256"] or sha(manifest_bytes) != physical["logical_manifest_sha256"]:
        raise ValueError("Logical manifest binding differs")
    manifest = json.loads(manifest_bytes)
    logical_rows = unique_rows(manifest["files"], "path", "logical member")
    if "PUBLIC-MANIFEST.json" in logical_rows:
        raise ValueError("Logical manifest must exclude itself")
    logical_rows["PUBLIC-MANIFEST.json"] = {"path":"PUBLIC-MANIFEST.json", **identity(manifest_bytes)}
    json_files = unique_rows(correspondence["files"], "logical_path", "JSON storage path")
    text_files = unique_rows(correspondence["text_views"], "logical_path", "text storage path")
    if set(json_files) & set(text_files) or not (set(json_files) | set(text_files)) <= set(logical_rows):
        raise ValueError("Storage selection overlaps or escapes logical population")
    if len(logical_rows) != correspondence["logical_file_count"]:
        raise ValueError("Logical file count differs")
    if out is not None:
        out.mkdir(parents=True)
    total = 0
    for name, expected in sorted(logical_rows.items()):
        data = decode(name, expected, json_files, text_files)
        total += len(data)
        if out is not None:
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    if total != correspondence["logical_byte_count"]:
        raise ValueError("Logical byte count differs")
    print(json.dumps({"physical_files":len(actual),"logical_files":len(logical_rows),"logical_bytes":total,"compressed_json_files":len(json_files),"text_reading_views":len(text_files),"stored_manifest_sha256":sha(physical_bytes),"logical_manifest_sha256":sha(manifest_bytes),"scientific_instruments_executed":0,"restored":out is not None},indent=2))


if __name__ == "__main__":
    main()
