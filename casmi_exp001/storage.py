"""Guard the experiment's large-data location on private Weka storage.

The repository may live on any filesystem. When storage enforcement is enabled,
the data entry at its root must be a symbolic link to one exact,
project-specific directory under /mnt/weka/<user>. Keeping this validation
separate from acquisition makes a mistaken local download fail before it can
silently consume local disk.
"""

from __future__ import annotations

import getpass
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


DEFAULT_WEKA_ROOT = Path("/mnt/weka")


class StorageError(ValueError):
    """Base exception for a rejected project-data storage layout."""


class StorageConfigurationError(StorageError):
    """Raised when the requested Weka location is not safe or complete."""


class StorageLayoutError(StorageError):
    """Raised when the repository's data path does not meet the policy."""


@dataclass(frozen=True)
class StorageLayout:
    """A validated storage arrangement for one repository."""

    repository_root: Path
    data_link: Path
    storage_root: Path
    weka_user_root: Path
    changed: bool = False

    def as_dict(self) -> dict[str, str | bool]:
        return {
            "repository_root": str(self.repository_root),
            "data_link": str(self.data_link),
            "storage_root": str(self.storage_root),
            "weka_user_root": str(self.weka_user_root),
            "changed": self.changed,
        }


def _resolve_repository_root(repository_root: Path | str) -> Path:
    root = Path(repository_root).expanduser().resolve(strict=False)
    if not root.is_dir():
        raise StorageConfigurationError(f"Repository root is not a directory: {root}")
    return root


def _resolve_user(user: str | None) -> str:
    resolved_user = getpass.getuser() if user is None else user
    if not isinstance(resolved_user, str) or not resolved_user:
        raise StorageConfigurationError("Weka user must be a non-empty string")
    if Path(resolved_user).name != resolved_user or resolved_user in {".", ".."}:
        raise StorageConfigurationError(f"Weka user is not a single path component: {resolved_user!r}")
    return resolved_user


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _validated_target(
    storage_root: Path | str,
    *,
    user: str | None,
    weka_root: Path | str,
) -> tuple[Path, Path]:
    configured = Path(storage_root).expanduser()
    if not configured.is_absolute():
        raise StorageConfigurationError(
            "data.storage_root must be an absolute project-specific Weka path"
        )

    canonical_target = configured.resolve(strict=False)
    canonical_weka_root = Path(weka_root).expanduser().resolve(strict=False)
    if not canonical_weka_root.is_absolute():
        raise StorageConfigurationError("weka_root must be absolute")
    weka_user_root = (canonical_weka_root / _resolve_user(user)).resolve(strict=False)
    if not _is_within(canonical_target, weka_user_root):
        raise StorageConfigurationError(
            "data.storage_root must resolve beneath the current user's Weka root "
            f"({weka_user_root}), not {canonical_target}"
        )
    if canonical_target == weka_user_root:
        raise StorageConfigurationError(
            "data.storage_root must be a distinct project directory beneath the Weka user root"
        )
    return canonical_target, weka_user_root


def _layout_for(
    repository_root: Path | str,
    storage_root: Path | str,
    *,
    user: str | None,
    weka_root: Path | str,
    changed: bool = False,
) -> StorageLayout:
    root = _resolve_repository_root(repository_root)
    target, weka_user_root = _validated_target(storage_root, user=user, weka_root=weka_root)
    data_link = root / "data"
    if data_link.resolve(strict=False) == target and not data_link.is_symlink():
        raise StorageConfigurationError(
            "data.storage_root must be separate from the repository's direct data path"
        )
    return StorageLayout(
        repository_root=root,
        data_link=data_link,
        storage_root=target,
        weka_user_root=weka_user_root,
        changed=changed,
    )


def _enforced_storage_root(config: Mapping[str, Any]) -> Path | str | None:
    data = config.get("data", {})
    if not isinstance(data, Mapping):
        raise StorageConfigurationError("Config field data must be a mapping")

    configured_root = data.get("storage_root")
    enforce = data.get("enforce_weka_project_storage", False)
    if not isinstance(enforce, bool):
        raise StorageConfigurationError("data.enforce_weka_project_storage must be boolean")
    if configured_root is None and not enforce:
        # The protocol config can opt out for isolated unit tests and pre-setup work.
        return None
    if not enforce:
        raise StorageConfigurationError(
            "data.storage_root is set but data.enforce_weka_project_storage is false"
        )
    if not isinstance(configured_root, str) or not configured_root.strip():
        raise StorageConfigurationError(
            "data.enforce_weka_project_storage requires a non-empty data.storage_root"
        )
    return configured_root


def validate_configured_data_storage(
    config: Mapping[str, Any],
    repository_root: Path | str,
    *,
    user: str | None = None,
    weka_root: Path | str = DEFAULT_WEKA_ROOT,
) -> StorageLayout | None:
    """Validate the enforced layout, or return None when it is opted out.

    A configured target is validated after resolving symlinks. This prevents a
    seemingly private Weka path from escaping through an intermediate symlink.
    """

    configured_root = _enforced_storage_root(config)
    if configured_root is None:
        return None
    layout = _layout_for(
        repository_root,
        configured_root,
        user=user,
        weka_root=weka_root,
    )
    if not layout.data_link.is_symlink():
        raise StorageLayoutError(
            f"Repository data path must be a symlink: {layout.data_link}"
        )
    try:
        resolved_data = layout.data_link.resolve(strict=True)
    except OSError as exc:
        raise StorageLayoutError(
            f"Repository data symlink cannot be resolved: {layout.data_link}"
        ) from exc
    if not resolved_data.is_dir():
        raise StorageLayoutError(
            f"Repository data symlink must resolve to a directory: {layout.data_link}"
        )
    if resolved_data != layout.storage_root:
        raise StorageLayoutError(
            "Repository data symlink resolves to a different location: "
            f"expected {layout.storage_root}, found {resolved_data}"
        )
    return layout


def _ensure_target_directory(target: Path) -> None:
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StorageLayoutError(f"Could not create Weka storage directory {target}: {exc}") from exc
    if not target.is_dir():
        raise StorageLayoutError(f"Weka storage root is not a directory: {target}")


def _local_data_is_empty_directory(data_link: Path) -> bool:
    if not data_link.exists():
        return False
    if not data_link.is_dir():
        raise StorageLayoutError(
            "Repository data path exists but is not an empty directory or symlink: "
            f"{data_link}"
        )
    try:
        next(data_link.iterdir())
    except StopIteration:
        return True
    raise StorageLayoutError(
        "Refusing to replace a non-empty local data directory; move or archive it manually: "
        f"{data_link}"
    )


def configure_data_storage(
    repository_root: Path | str,
    storage_root: Path | str,
    *,
    user: str | None = None,
    weka_root: Path | str = DEFAULT_WEKA_ROOT,
) -> StorageLayout:
    """Create an approved target and make repository data a safe symlink.

    Existing non-empty local data and existing links to another target are never
    deleted, moved, or repointed. An empty local data directory may be replaced
    because it contains no experiment artifacts.
    """

    layout = _layout_for(
        repository_root,
        storage_root,
        user=user,
        weka_root=weka_root,
    )
    data_link = layout.data_link
    if data_link.is_symlink():
        resolved_link = data_link.resolve(strict=False)
        if resolved_link != layout.storage_root:
            raise StorageLayoutError(
                "Refusing to repoint an existing data symlink: "
                f"{data_link} -> {resolved_link} (expected {layout.storage_root})"
            )
        _ensure_target_directory(layout.storage_root)
        return layout

    replace_empty_directory = _local_data_is_empty_directory(data_link)
    # Inspect local state before creating anything under Weka, so a rejected
    # non-empty directory has no side effect outside the repository either.
    _ensure_target_directory(layout.storage_root)

    temporary_link = layout.repository_root / f".data-storage-link-{uuid.uuid4().hex}"
    try:
        try:
            os.symlink(layout.storage_root, temporary_link, target_is_directory=True)
        except OSError as exc:
            raise StorageLayoutError(
                f"Could not prepare data symlink {temporary_link}: {exc}"
            ) from exc
        if replace_empty_directory:
            try:
                data_link.rmdir()
            except OSError as exc:
                raise StorageLayoutError(
                    f"Could not replace empty local data directory {data_link}: {exc}"
                ) from exc
        try:
            os.replace(temporary_link, data_link)
        except OSError as exc:
            if replace_empty_directory and not data_link.exists():
                # Restore the known-empty directory if the atomic replacement failed.
                data_link.mkdir()
            raise StorageLayoutError(f"Could not create data symlink {data_link}: {exc}") from exc
    finally:
        if temporary_link.exists() or temporary_link.is_symlink():
            temporary_link.unlink()

    return StorageLayout(
        repository_root=layout.repository_root,
        data_link=layout.data_link,
        storage_root=layout.storage_root,
        weka_user_root=layout.weka_user_root,
        changed=True,
    )
