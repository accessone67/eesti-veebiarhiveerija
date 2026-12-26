# -*- coding: utf-8 -*-
"""Väljundfailide JSON-skeemide testid.

Kontrollitakse kahte asja:
  1. `schemas/*.schema.json` on korrektne JSON ja sisaldab vajalikke võtmeid;
  2. tegelikud ekspordid (`exports/*.json`) vastavad skeemile.

Väike sisseehitatud valideerija katab täpselt selle alamhulga, mida skeemides
kasutame (type, required, properties, items, enum, minimum/maximum) – nii ei
sõltu testid välisest teegist (jsonschema) olemasolust CI-s.
"""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}

PAIRS = [
    ("status.schema.json", "exports/status.json"),
    ("roster-muudatused.schema.json", "exports/roster-muudatused.json"),
    ("index.schema.json", "exports/index.json"),
    ("asutused.schema.json", "exports/asutused.json"),
    ("link-rot.schema.json", "exports/link-rot.json"),
    ("badge.schema.json", "exports/badge.json"),
    ("trend.schema.json", "exports/trend.json"),
    ("dns-status.schema.json", "exports/dns-status.json"),
    ("summary.schema.json", "exports/summary.json"),
    ("coverage.schema.json", "exports/coverage.json"),
    ("koosseis-ajajoon.schema.json", "exports/koosseis-ajajoon.json"),
    ("watchlist.schema.json", "exports/watchlist.json"),
    ("feed.schema.json", "exports/feed.json"),
    ("changes-by-day.schema.json", "exports/changes-by-day.json"),
]


def validate(instance, schema, path="$"):
    """Tagastab nimekirja rikkumistest (tühi = korras)."""
    errors = []
    expected = schema.get("type")
    if expected:
        names = expected if isinstance(expected, list) else [expected]
        ok = False
        for name in names:
            py = TYPES.get(name)
            if py is None:
                continue
            if name == "integer" and isinstance(instance, bool):
                continue
            if isinstance(instance, py):
                ok = True
        if not ok:
            errors.append("%s: oodatud tüüp %s, saadi %s" % (path, expected, type(instance).__name__))
            return errors
    if "enum" in schema and instance not in schema["enum"]:
        errors.append("%s: väärtus %r ei ole lubatud loendis %s" % (path, instance, schema["enum"]))
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append("%s: %r < minimum %r" % (path, instance, schema["minimum"]))
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append("%s: %r > maximum %r" % (path, instance, schema["maximum"]))
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append("%s: puudub kohustuslik väli %r" % (path, key))
        for key, subschema in schema.get("properties", {}).items():
            if key in instance:
                errors += validate(instance[key], subschema, "%s.%s" % (path, key))
    if isinstance(instance, list) and "items" in schema:
        for i, item in enumerate(instance[:200]):
            errors += validate(item, schema["items"], "%s[%d]" % (path, i))
    return errors


class SchemaFilesTest(unittest.TestCase):
    def test_schemas_are_valid_json_with_required_keys(self):
        schema_dir = os.path.join(ROOT, "schemas")
        files = sorted(os.listdir(schema_dir))
        self.assertGreaterEqual(len(files), 5)
        for name in files:
            with open(os.path.join(schema_dir, name), encoding="utf-8") as fh:
                schema = json.load(fh)
            self.assertIn("$schema", schema, name)
            self.assertIn("title", schema, name)
            self.assertEqual(schema.get("type"), "object", name)
            self.assertIn("required", schema, name)


class ExportsMatchSchemaTest(unittest.TestCase):
    def _check(self, schema_name, data_path):
        with open(os.path.join(ROOT, "schemas", schema_name), encoding="utf-8") as fh:
            schema = json.load(fh)
        with open(os.path.join(ROOT, data_path), encoding="utf-8") as fh:
            data = json.load(fh)
        errors = validate(data, schema)
        self.assertEqual(errors, [], "%s ei vasta skeemile %s" % (data_path, schema_name))

    def test_status_matches_schema(self):
        self._check("status.schema.json", "exports/status.json")

    def test_roster_matches_schema(self):
        self._check("roster-muudatused.schema.json", "exports/roster-muudatused.json")

    def test_index_matches_schema(self):
        self._check("index.schema.json", "exports/index.json")

    def test_asutused_matches_schema(self):
        self._check("asutused.schema.json", "exports/asutused.json")

    def test_link_rot_matches_schema(self):
        self._check("link-rot.schema.json", "exports/link-rot.json")

    def test_badge_matches_schema(self):
        self._check("badge.schema.json", "exports/badge.json")

    def test_trend_matches_schema(self):
        self._check("trend.schema.json", "exports/trend.json")

    def test_dns_status_matches_schema(self):
        self._check("dns-status.schema.json", "exports/dns-status.json")

    def test_summary_matches_schema(self):
        self._check("summary.schema.json", "exports/summary.json")


class ValidatorSelfTest(unittest.TestCase):
    def test_detects_missing_required(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
        self.assertEqual(validate({}, schema), ["$: puudub kohustuslik väli 'a'"])

    def test_detects_wrong_type(self):
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
        self.assertTrue(validate({"a": "x"}, schema))

    def test_integer_rejects_bool(self):
        schema = {"type": "integer"}
        self.assertTrue(validate(True, schema))


if __name__ == "__main__":
    unittest.main()
