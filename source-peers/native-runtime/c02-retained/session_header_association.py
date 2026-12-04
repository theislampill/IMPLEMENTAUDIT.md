"""Compare supplied rollout SessionMeta identity fields with a supplied thread identity."""
from dataclasses import dataclass, field
from decimal import Context, Decimal, DecimalException, InvalidOperation
from functools import partial
import hashlib
import json

from retained_connection import ThreadIdentity, _absolute, _unique
from single_turn_connection import _check_scalar_strings


MAX_HEADER_BYTES = 256 * 1024
_ENVELOPE = {"timestamp", "type", "payload"}
_REQUIRED_STRINGS = ("id", "timestamp", "cwd", "originator", "cli_version")
_MISSING = object()


@dataclass(frozen=True)
class HeaderProjection:
    thread_id: str
    session_id_state: str
    session_id_value: str | None
    effective_session_id: str
    ordinal_state: str
    ordinal: int | None
    record_timestamp: str
    session_timestamp: str
    payload_fields: frozenset[str]


@dataclass(frozen=True)
class HeaderAssociation:
    kind: str
    reason: str | None
    raw: bytes = field(repr=False)
    sha256: str | None
    identity: ThreadIdentity | None
    header: HeaderProjection | None


def _identifier(value):
    return type(value) is str and 1 <= len(value) <= 512


def _snapshot(identity):
    if type(identity) is not ThreadIdentity:
        return None
    thread = getattr(identity, "thread_id", _MISSING)
    session = getattr(identity, "session_id", _MISSING)
    state = getattr(identity, "path_state", _MISSING)
    path = getattr(identity, "path", _MISSING)
    if not (_identifier(thread) and _identifier(session) and type(state) is str):
        return None
    if state == "string":
        if type(path) is not str or len(path) > 4096 or not _absolute(path):
            return None
    elif state not in ("absent", "null") or path is not None:
        return None
    try:
        for value in (thread, session, path):
            _check_scalar_strings(value)
    except UnicodeEncodeError:
        return None
    return ThreadIdentity(thread, session, state, path)


def _reject_constant(token):
    raise ValueError("nonfinite JSON constant")


def _valid_envelope(record):
    if type(record) is not dict or record.keys() - {"ordinal"} != _ENVELOPE:
        return False
    ordinal = record.get("ordinal")
    return (
        record["type"] == "session_meta"
        and type(record["timestamp"]) is str
        and type(record["payload"]) is dict
        and (ordinal is None or type(ordinal) is int and 0 <= ordinal < 2**64)
    )


def _project(record):
    data = record["payload"]
    if not all(type(data.get(key)) is str for key in _REQUIRED_STRINGS):
        return None
    thread = data["id"]
    if not _identifier(thread):
        return None
    explicit = "session_id" in data
    session = data.get("session_id")
    if explicit and not _identifier(session):
        return None
    ordinal = record.get("ordinal")
    ordinal_state = "absent"
    if "ordinal" in record:
        ordinal_state = "null" if ordinal is None else "integer"
    return HeaderProjection(
        thread_id=thread, session_id_state="string" if explicit else "absent",
        session_id_value=session, effective_session_id=session if explicit else thread,
        ordinal_state=ordinal_state, ordinal=ordinal, record_timestamp=record["timestamp"],
        session_timestamp=data["timestamp"], payload_fields=frozenset(data),
    )


def compare_session_meta_identity(first_line: bytes, identity: ThreadIdentity) -> HeaderAssociation:
    """Check two exact identifiers. Preserve the supplied bytes and member presence."""
    if type(first_line) is not bytes:
        raise TypeError("first_line must be exact bytes")
    size = len(first_line)
    if size > MAX_HEADER_BYTES:
        return HeaderAssociation("REFUSED", "HEADER_SIZE", first_line, None, None, None)
    digest = hashlib.sha256(first_line).hexdigest()
    snapshot = None

    def refuse(reason, header=None):
        return HeaderAssociation("REFUSED", reason, first_line, digest, snapshot, header)

    if not size:
        return refuse("HEADER_SIZE")
    snapshot = _snapshot(identity)
    if snapshot is None:
        return refuse("IDENTITY_SHAPE")
    if not first_line.endswith(b"\n") or first_line.count(b"\n") != 1:
        return refuse("HEADER_FRAME")
    try:
        text = first_line.decode("utf-8")
    except UnicodeDecodeError:
        return refuse("HEADER_FRAME")
    try:
        # Decimal constructs the exact value. Keep its conversion signals local to this parse.
        parse_decimal = partial(Decimal, context=Context(traps=[InvalidOperation]))
        record = json.loads(text, object_pairs_hook=_unique, parse_constant=_reject_constant,
                            parse_float=parse_decimal)
        _check_scalar_strings(record)
    except (ValueError, DecimalException, RecursionError):
        return refuse("HEADER_JSON")
    if not _valid_envelope(record):
        return refuse("HEADER_ENVELOPE")
    header = _project(record)
    if header is None:
        return refuse("HEADER_PAYLOAD")
    if header.thread_id != snapshot.thread_id:
        return refuse("THREAD_ID_MISMATCH", header)
    if header.effective_session_id != snapshot.session_id:
        return refuse("SESSION_ID_MISMATCH", header)
    return HeaderAssociation("SESSION_META_IDENTITY_FIELDS_COMPATIBLE", None,
                             first_line, digest, snapshot, header)
