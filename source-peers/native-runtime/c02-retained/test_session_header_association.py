"""Synthetic, in-memory SessionMeta comparison controls."""
from contextlib import ExitStack
from dataclasses import FrozenInstanceError, fields, replace
from decimal import Inexact, InvalidOperation, localcontext
import hashlib
import json
import unittest
from unittest.mock import patch

from retained_connection import ThreadIdentity
import session_header_association as association
from session_header_association import MAX_HEADER_BYTES, compare_session_meta_identity


IDENTITY = ThreadIdentity("child", "root", "absent", None)
COMPATIBLE = "SESSION_META_IDENTITY_FIELDS_COMPATIBLE"


def payload(**updates):
    return {
        "id": "child", "session_id": "root", "timestamp": "created",
        "cwd": "/synthetic", "originator": "fixture", "cli_version": "fixture",
        "source": "cli", **updates,
    }


def line(data=None, **envelope):
    record = {"timestamp": "written", "type": "session_meta",
              "payload": payload() if data is None else data, **envelope}
    return json.dumps(record, separators=(",", ":")).encode("utf-8") + b"\n"


class HeaderTests(unittest.TestCase):
    def compatible(self, raw, identity=IDENTITY):
        result = compare_session_meta_identity(raw, identity)
        self.assertEqual(result.kind, COMPATIBLE)
        self.assertIsNone(result.reason)
        self.assertIs(result.raw, raw)
        self.assertEqual(result.sha256, hashlib.sha256(raw).hexdigest())
        return result

    def refused(self, reason, raw, identity=IDENTITY):
        result = compare_session_meta_identity(raw, identity)
        self.assertEqual((result.kind, result.reason), ("REFUSED", reason))
        self.assertIs(result.raw, raw)
        digest = hashlib.sha256(raw).hexdigest() if len(raw) <= MAX_HEADER_BYTES else None
        self.assertEqual(result.sha256, digest)
        if reason in ("THREAD_ID_MISMATCH", "SESSION_ID_MISMATCH"):
            self.assertIsNotNone(result.header)
        else:
            self.assertIsNone(result.header)
        return result

    def test_explicit_distinct_thread_and_session(self):
        result = self.compatible(line())
        self.assertEqual(result.identity, IDENTITY)
        self.assertIsNot(result.identity, IDENTITY)
        self.assertEqual(result.header.thread_id, "child")
        self.assertEqual(result.header.session_id_state, "string")
        self.assertEqual(result.header.session_id_value, "root")
        self.assertEqual(result.header.effective_session_id, "root")

    def test_absent_session_fallback_preserves_absence(self):
        data = payload()
        del data["session_id"]
        raw = line(data)
        result = self.compatible(raw, replace(IDENTITY, session_id="child"))
        self.assertEqual(result.header.session_id_state, "absent")
        self.assertIsNone(result.header.session_id_value)
        self.assertEqual(result.header.effective_session_id, "child")
        self.assertNotIn("session_id", result.header.payload_fields)
        self.assertNotIn(b"session_id", result.raw)
        self.refused("SESSION_ID_MISMATCH", raw)

    def test_null_and_wrong_session_types_do_not_fallback(self):
        for value in (None, "", True, 1, [], {}, "s" * 513):
            with self.subTest(value=value):
                self.refused("HEADER_PAYLOAD", line(payload(session_id=value)))
        for thread, session, reason in (
            ("root", "child", "THREAD_ID_MISMATCH"),
            ("Child", "root", "THREAD_ID_MISMATCH"),
            ("child", "Root", "SESSION_ID_MISMATCH"),
        ):
            with self.subTest(thread=thread, session=session):
                identity = replace(IDENTITY, thread_id=thread, session_id=session)
                result = self.refused(reason, line(), identity)
                self.assertEqual(result.header.thread_id, "child")
                self.assertEqual(result.header.effective_session_id, "root")


    def test_path_states_are_data_only(self):
        for state, path in (("absent", None), ("null", None), ("string", "/invented/missing")):
            with self.subTest(state=state):
                identity = replace(IDENTITY, path_state=state, path=path)
                self.assertEqual(self.compatible(line(), identity).identity, identity)
        for state, path in (("absent", "/x"), ("null", ""), ("string", None),
                            ("string", "relative"), ("string", "/x\0y"),
                            ("string", "/" + "x" * 4096), ("string", "/\udfff"),
                            ("unknown", None), (True, None)):
            with self.subTest(state=state, path=path):
                identity = replace(IDENTITY, path_state=state, path=path)
                self.assertIsNone(self.refused("IDENTITY_SHAPE", line(), identity).identity)
        identity = replace(IDENTITY, path_state="string", path="/" + "x" * 4095)
        self.compatible(line(), identity)

    def test_timestamps_have_no_clock_relation(self):
        raw = line(payload(timestamp="2099-12-31"), timestamp="1900-01-01")
        header = self.compatible(raw).header
        self.assertEqual((header.session_timestamp, header.record_timestamp),
                         ("2099-12-31", "1900-01-01"))
        self.refused("HEADER_ENVELOPE", line(timestamp=1))
        self.refused("HEADER_PAYLOAD", line(payload(timestamp=None)))

    def test_ordinal_presence_u64_and_nonzero(self):
        self.assertEqual(self.compatible(line()).header.ordinal_state, "absent")
        for value, state in ((None, "null"), (0, "integer"), (37, "integer"),
                             (2**64 - 1, "integer")):
            with self.subTest(value=value):
                header = self.compatible(line(ordinal=value)).header
                self.assertEqual((header.ordinal_state, header.ordinal), (state, value))
        for value in (-1, True, 1.0, 0.25, 2**64, "0"):
            with self.subTest(value=value):
                self.refused("HEADER_ENVELOPE", line(ordinal=value))

    def test_single_line_utf8_and_exact_bytes(self):
        raw = line(payload(note="a\nb"))
        variants = (raw, b" \t" + raw, raw[:-1] + b"\r\n")
        self.assertEqual(len({self.compatible(v).sha256 for v in variants}), len(variants))
        for bad in (raw[:-1], raw + raw, raw + b"\n", b"\xff\n"):
            with self.subTest(raw=bad):
                self.refused("HEADER_FRAME", bad)
        for bad in (b"\xef\xbb\xbf" + raw, raw[:-1] + b"x\n", b"{]\n"):
            with self.subTest(raw=bad):
                self.refused("HEADER_JSON", bad)

    def test_duplicate_members_and_scalar_strings(self):
        raw = line()
        for field, insertion in (
            (b'"id":', b'"id":"other","id":'),
            (b'"session_id":', br'"\u0073ession_id":"other","session_id":'),
            (b'"type":', b'"type":"other","type":'),
            (b'"source":', br'"nested":{"a":1,"\u0061":2},"source":'),
            (b'"source":', br'"\udfff":42,"source":'),
            (b'"source":', br'"nested":[{"note":"\udfff"}],"source":'),
        ):
            with self.subTest(insertion=insertion):
                self.refused("HEADER_JSON", raw.replace(field, insertion))
        symbol = "\U0001f680"
        identity = replace(IDENTITY, thread_id=symbol)
        self.assertEqual(self.compatible(line(payload(id=symbol)), identity).header.thread_id, symbol)

    def test_nonfinite_and_json_limits_refuse(self):
        raw = line(payload(nested=["TOKEN"]))
        for literal in (b"NaN", b"Infinity", b"-Infinity", b"[" * 3000 + b"]" * 3000):
            with self.subTest(literal=literal[:32]):
                self.refused("HEADER_JSON", raw.replace(b'"TOKEN"', literal))
        huge = raw.replace(b'"TOKEN"', b"1e999999999999999999999999999")
        for trap in (True, False):
            with localcontext() as caller:
                caller.prec = 2
                caller.Emax = 3
                caller.traps[InvalidOperation] = trap
                caller.traps[Inexact] = True
                caller.clear_flags()
                caller.flags[Inexact] = True
                flags = dict(caller.flags)
                traps = dict(caller.traps)
                for literal in (b"1.2500", b"1e500"):
                    with self.subTest(trap=trap, finite=literal):
                        self.compatible(raw.replace(b'"TOKEN"', literal))
                        self.assertEqual(dict(caller.flags), flags)
                with self.subTest(trap=trap, check="decoder limit"):
                    self.refused("HEADER_JSON", huge)
                with self.subTest(trap=trap, check="caller context"):
                    self.assertEqual(dict(caller.flags), flags)
                    self.assertEqual(dict(caller.traps), traps)

    def test_projection_scope_and_opaque_metadata(self):
        for raw in (line(extra=1), line(type="message"), b"[]\n",
                    line().replace(b'"payload":', b'"other":'), line(data=[])):
            self.refused("HEADER_ENVELOPE", raw)
        self.refused("HEADER_PAYLOAD", line({"meta": payload()}))
        for key in ("id", "timestamp", "cwd", "originator", "cli_version"):
            for bad_type in (True, {}, None):
                self.refused("HEADER_PAYLOAD", line(payload(**{key: bad_type})))
            data = payload()
            del data[key]
            self.refused("HEADER_PAYLOAD", line(data))
        for thread in ("", "z" * 513):
            self.refused("HEADER_PAYLOAD", line(payload(id=thread)))
        for note in ("synthetic text A", "synthetic text B"):
            data = payload(base_instructions={"text": note}, git={"unknown": [42]},
                           extension={"grant": "asserted"}, model_provider=[])
            result = self.compatible(line(data))
            self.assertEqual(result.header.payload_fields, frozenset(data))
            self.assertIs(type(result.header.payload_fields), frozenset)
            self.assertFalse(hasattr(result, "accept"))
            self.assertFalse(hasattr(result, "current"))

    def test_header_ceiling_and_oversize_no_parse(self):
        raw = line()
        exact = b" " * (MAX_HEADER_BYTES - len(raw)) + raw
        self.compatible(exact)
        over = b" " + exact
        with patch.object(association.hashlib, "sha256", side_effect=AssertionError), \
                patch.object(association.json, "loads", side_effect=AssertionError):
            self.refused("HEADER_SIZE", over)
        self.refused("HEADER_SIZE", b"", object())

    def test_exact_input_types_no_coercion(self):
        class Trap:
            def __bytes__(self):
                raise AssertionError("conversion")

            def __getattr__(self, key):
                raise AssertionError("attribute access")

        class SubBytes(bytes):
            pass

        class SubString(str):
            def encode(self, *args):
                raise AssertionError("encoding a subclass")

        for value in ("", bytearray(), memoryview(b""), SubBytes(b""), Trap()):
            with self.assertRaises(TypeError):
                compare_session_meta_identity(value, IDENTITY)
        for invalid in (Trap(), object.__new__(ThreadIdentity),
                        replace(IDENTITY, thread_id=True), replace(IDENTITY, session_id=""),
                        replace(IDENTITY, session_id="z" * 513), replace(IDENTITY, thread_id="\ud800"),
                        replace(IDENTITY, thread_id=SubString("child")),
                        replace(IDENTITY, path_state="string", path=SubString("/x"))):
            self.assertIsNone(self.refused("IDENTITY_SHAPE", b"invalid frame", invalid).identity)
        for key in ("thread_id", "session_id"):
            identity = replace(IDENTITY, **{key: "x" * 512})
            data = payload(**{"id" if key == "thread_id" else "session_id": "x" * 512})
            self.compatible(line(data), identity)

    def test_immutable_result_and_refusal_preservation(self):
        identity = replace(IDENTITY)
        raw = line(payload(extension={"note": ["body-only-marker"]}))
        result = self.compatible(raw, identity)
        with self.assertRaises(FrozenInstanceError):
            result.kind = "other"
        with self.assertRaises(FrozenInstanceError):
            result.header.ordinal = 42
        with self.assertRaises(FrozenInstanceError):
            result.identity.thread_id = "edited"
        object.__setattr__(identity, "thread_id", "edited")
        self.assertEqual(result.identity.thread_id, "child")
        self.assertEqual({f.name for f in fields(result.header)}, {
            "thread_id", "session_id_state", "session_id_value", "effective_session_id",
            "ordinal_state", "ordinal", "record_timestamp", "session_timestamp", "payload_fields",
        })
        refused = self.refused("THREAD_ID_MISMATCH", raw, identity)
        for value in (result, refused):
            self.assertNotIn("body-only-marker", repr(value))
            self.assertNotIn(raw.decode().rstrip(), repr(value))

    def test_pure_comparison_no_delegated_effects(self):
        class ObservationLike:
            def current(self):
                raise AssertionError("delegation")

        raw = line()
        identity = replace(IDENTITY, path_state="string", path="/invented/nowhere")
        with ExitStack() as stack:
            for name in ("builtins.open", "io.open", "os.open", "os.stat", "os.lstat",
                         "os.path.realpath", "os.access", "subprocess.Popen", "socket.socket",
                         "time.time", "time.monotonic", "time.perf_counter"):
                stack.enter_context(patch(name, side_effect=AssertionError(name)))
            self.compatible(raw, identity)
            self.refused("HEADER_FRAME", b"x", identity)
            self.refused("IDENTITY_SHAPE", raw, ObservationLike())


if __name__ == "__main__":
    unittest.main()
