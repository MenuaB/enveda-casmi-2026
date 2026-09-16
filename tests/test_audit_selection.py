"""Synthetic tests for corrected audit/split helper semantics.

These fixtures deliberately avoid reading the CASMI release.  They verify the
selection invariants only; they are not evidence about the data or accuracy.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from casmi_exp001.audit import _audit_key, _choose_query_group, _path, _split_key


def _row(
    row_index: int,
    *,
    group: str = "source|identity:QUERY",
    content_hash: str | None,
    quality: float = 1.0,
    usable: bool = True,
    energy_class: str = "singleton",
    collision_energy_json: str | None = "[10.0]",
) -> dict[str, object]:
    return {
        "row_index": row_index,
        "group_key": group,
        "content_hash": content_hash,
        "quality": quality,
        "usable": usable,
        "energy_class": energy_class,
        "collision_energy_json": collision_energy_json,
    }


class QueryGroupSelectionTest(unittest.TestCase):
    def test_filters_unusable_deduplicates_content_and_prioritizes_energy_diversity(self) -> None:
        rows = [
            _row(0, content_hash="same", quality=0.1),
            _row(1, content_hash="same", quality=0.99),
            _row(2, content_hash="same-energy-second", quality=0.98),
            _row(3, content_hash="energy-20", quality=0.30, collision_energy_json="[20.0]"),
            _row(4, content_hash="merged", quality=0.20, energy_class="merged", collision_energy_json="[10.0,20.0]"),
            _row(5, content_hash="missing", quality=0.10, energy_class="missing", collision_energy_json=None),
            _row(6, content_hash="bad-spectrum", quality=1.0, usable=False),
            _row(7, content_hash=None, quality=1.0, usable=True),
        ]
        group, selected, accounting = _choose_query_group(rows, max_views=4)
        self.assertEqual(group, "source|identity:QUERY")
        self.assertEqual(accounting["views_usable_before_content_dedup"], 6)
        self.assertEqual(accounting["views_after_content_dedup_before_cap"], 5)
        self.assertEqual(accounting["energy_conditions_before_cap"], 4)
        self.assertEqual(
            [row["content_hash"] for row in selected],
            ["same", "energy-20", "merged", "missing"],
        )
        self.assertEqual(selected[0]["row_index"], 1)
        self.assertNotIn("same-energy-second", [row["content_hash"] for row in selected])
        self.assertNotIn("bad-spectrum", [row["content_hash"] for row in selected])

    def test_group_choice_uses_deduplicated_usable_content_not_raw_row_count(self) -> None:
        rows = [
            _row(0, group="raw-heavy", content_hash="duplicate", quality=0.2),
            _row(1, group="raw-heavy", content_hash="duplicate", quality=0.3),
            _row(2, group="raw-heavy", content_hash="duplicate", quality=0.4),
            _row(3, group="diverse", content_hash="first", quality=0.5),
            _row(4, group="diverse", content_hash="second", quality=0.6, collision_energy_json="[20.0]"),
            _row(5, group="diverse", content_hash="unusable", quality=1.0, usable=False),
        ]
        group, selected, accounting = _choose_query_group(rows, max_views=16)
        self.assertEqual(group, "diverse")
        self.assertEqual([row["content_hash"] for row in selected], ["second", "first"])
        self.assertEqual(accounting["views_usable_before_content_dedup"], 2)
        self.assertEqual(accounting["views_after_content_dedup_before_cap"], 2)

    def test_rejects_rows_without_usable_content_hashes(self) -> None:
        with self.assertRaisesRegex(ValueError, "No usable content-hashed"):
            _choose_query_group(
                [
                    _row(0, content_hash="present", usable=False),
                    _row(1, content_hash=None, usable=True),
                ],
                max_views=16,
            )


class AuditSplitHelperTest(unittest.TestCase):
    def test_path_and_immutable_key_helpers_are_deterministic_and_sensitive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "exp001.yaml"
            config_path.write_text("seed: 123\n", encoding="utf-8")
            self.assertEqual(_path(root, "data/processed/audit"), root / "data/processed/audit")
            absolute = root / "already-absolute"
            self.assertEqual(_path(root, str(absolute)), absolute)
            audit_key = _audit_key("a" * 64, config_path)
            self.assertEqual(audit_key, _audit_key("a" * 64, config_path))
            self.assertNotEqual(audit_key, _audit_key("b" * 64, config_path))
            self.assertRegex(audit_key, r"^[0-9a-f]{16}$")
            audit = {"training_sha256": "a" * 64, "audit_key": audit_key}
            split_key = _split_key(audit, config_path)
            self.assertEqual(split_key, _split_key(audit, config_path))
            self.assertNotEqual(split_key, _split_key({**audit, "audit_key": "different"}, config_path))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
