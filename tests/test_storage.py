"""Safety tests for private Weka project storage."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from casmi_exp001.storage import (
    StorageConfigurationError,
    StorageLayoutError,
    configure_data_storage,
    validate_configured_data_storage,
)


class WekaStorageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.weka_root = self.root / "mnt" / "weka"
        self.user = "researcher"
        self.target = self.weka_root / self.user / "data" / "casmi-exp001"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def config(self, storage_root: Path | None = None) -> dict[str, object]:
        data: dict[str, object] = {"enforce_weka_project_storage": True}
        if storage_root is not None:
            data["storage_root"] = str(storage_root)
        return {"data": data}

    def test_opt_out_without_storage_fields_is_allowed(self) -> None:
        self.assertIsNone(
            validate_configured_data_storage(
                {"data": {}}, self.repo, user=self.user, weka_root=self.weka_root
            )
        )

    def test_enforcement_requires_an_absolute_project_target(self) -> None:
        with self.assertRaises(StorageConfigurationError):
            validate_configured_data_storage(
                self.config(), self.repo, user=self.user, weka_root=self.weka_root
            )
        with self.assertRaises(StorageConfigurationError):
            configure_data_storage(
                self.repo,
                self.root / "not-weka" / "casmi-exp001",
                user=self.user,
                weka_root=self.weka_root,
            )
        with self.assertRaises(StorageConfigurationError):
            configure_data_storage(
                self.repo,
                self.weka_root / self.user,
                user=self.user,
                weka_root=self.weka_root,
            )

    def test_storage_root_without_enforcement_is_rejected(self) -> None:
        with self.assertRaises(StorageConfigurationError):
            validate_configured_data_storage(
                {"data": {"storage_root": str(self.target)}},
                self.repo,
                user=self.user,
                weka_root=self.weka_root,
            )

    def test_configured_layout_requires_exact_matching_symlink(self) -> None:
        configured = configure_data_storage(
            self.repo, self.target, user=self.user, weka_root=self.weka_root
        )
        self.assertTrue(configured.changed)
        self.assertTrue((self.repo / "data").is_symlink())
        self.assertEqual((self.repo / "data").resolve(), self.target.resolve())

        validated = validate_configured_data_storage(
            self.config(self.target),
            self.repo,
            user=self.user,
            weka_root=self.weka_root,
        )
        self.assertIsNotNone(validated)
        assert validated is not None
        self.assertEqual(validated.storage_root, self.target.resolve())

    def test_mismatched_existing_symlink_is_rejected_without_repointing(self) -> None:
        other_target = self.weka_root / self.user / "data" / "other-project"
        other_target.mkdir(parents=True)
        (self.repo / "data").symlink_to(other_target, target_is_directory=True)

        with self.assertRaises(StorageLayoutError):
            validate_configured_data_storage(
                self.config(self.target),
                self.repo,
                user=self.user,
                weka_root=self.weka_root,
            )
        with self.assertRaises(StorageLayoutError):
            configure_data_storage(
                self.repo, self.target, user=self.user, weka_root=self.weka_root
            )
        self.assertEqual((self.repo / "data").resolve(), other_target.resolve())
        self.assertFalse(self.target.exists())

    def test_nonempty_local_data_is_not_moved_or_deleted(self) -> None:
        local_data = self.repo / "data"
        local_data.mkdir()
        marker = local_data / "keep-me.txt"
        marker.write_text("do not move", encoding="utf-8")

        with self.assertRaises(StorageLayoutError):
            configure_data_storage(
                self.repo, self.target, user=self.user, weka_root=self.weka_root
            )
        self.assertTrue(marker.is_file())
        self.assertFalse(local_data.is_symlink())
        self.assertFalse(self.target.exists())

    def test_empty_local_data_directory_can_be_replaced(self) -> None:
        (self.repo / "data").mkdir()
        configured = configure_data_storage(
            self.repo, self.target, user=self.user, weka_root=self.weka_root
        )
        self.assertTrue(configured.changed)
        self.assertTrue((self.repo / "data").is_symlink())
        self.assertEqual((self.repo / "data").resolve(), self.target.resolve())


if __name__ == "__main__":
    unittest.main()
