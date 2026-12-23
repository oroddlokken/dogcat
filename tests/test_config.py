"""Tests for config module."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from dogcat import config as config_module
from dogcat.config import (
    CONFIG_FILENAME,
    DEFAULT_PREFIX,
    LOCAL_CONFIG_FILENAME,
    DogcatConfig,
    _detect_namespace_from_directory,
    _detect_namespace_from_issues,
    _resolve_dogcats_path,
    extract_namespace,
    get_config_path,
    get_local_config_path,
    get_namespace,
    get_namespace_filter,
    load_config,
    load_local_config,
    load_shared_config,
    migrate_config_keys,
    parse_dogcatrc,
    save_config,
    save_local_config,
    set_namespace,
)
from dogcat.constants import DOGCATRC_FILENAME


class TestExtractPrefix:
    """Tests for extract_namespace function."""

    def test_extract_simple_prefix(self) -> None:
        """Extract prefix from standard issue ID."""
        assert extract_namespace("search-8qx") == "search"

    def test_extract_prefix_with_numbers(self) -> None:
        """Extract prefix containing numbers."""
        assert extract_namespace("proj123-abc") == "proj123"

    def test_extract_multi_hyphen_prefix(self) -> None:
        """Extract prefix with multiple hyphens (before last hyphen)."""
        assert extract_namespace("my-cool-project-xyz") == "my-cool-project"

    def test_extract_prefix_no_hyphen(self) -> None:
        """Return None if no hyphen in ID."""
        assert extract_namespace("nohyphen") is None

    def test_extract_prefix_empty_string(self) -> None:
        """Return None for empty string."""
        assert extract_namespace("") is None

    def test_extract_prefix_single_char_prefix(self) -> None:
        """Extract single character prefix."""
        assert extract_namespace("x-123") == "x"

    def test_extract_prefix_long_hash(self) -> None:
        """Extract prefix with longer hash portion."""
        assert extract_namespace("myapp-a1b2c3d4") == "myapp"

    def test_extract_prefix_hyphen_only(self) -> None:
        """Return None for hyphen-only string."""
        assert extract_namespace("-") is None

    def test_extract_prefix_trailing_hyphen(self) -> None:
        """Handle trailing hyphen."""
        assert extract_namespace("prefix-") == "prefix"

    def test_extract_prefix_leading_hyphen(self) -> None:
        """Handle leading hyphen."""
        assert extract_namespace("-suffix") is None  # Empty prefix before hyphen


class TestGetConfigPath:
    """Tests for get_config_path function."""

    def test_returns_path_object(self, tmp_path: Path) -> None:
        """Returns a Path object."""
        result = get_config_path(str(tmp_path))
        assert isinstance(result, Path)

    def test_appends_config_filename(self, tmp_path: Path) -> None:
        """Appends config filename to directory."""
        result = get_config_path(str(tmp_path))
        assert result == tmp_path / CONFIG_FILENAME

    def test_handles_trailing_slash(self, tmp_path: Path) -> None:
        """Handles directory with trailing slash."""
        result = get_config_path(str(tmp_path) + "/")
        assert result.name == CONFIG_FILENAME


class TestLoadSaveConfig:
    """Tests for load_config and save_config functions."""

    def test_load_nonexistent_config(self, tmp_path: Path) -> None:
        """Loading nonexistent config returns empty dict."""
        config = load_config(str(tmp_path / ".dogcats"))
        assert config.to_dict() == {}

    def test_save_and_load_config(self, tmp_path: Path) -> None:
        """Save and load config roundtrip."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        config = {"namespace": "myproject", "other": "value"}
        save_config(str(dogcats_dir), DogcatConfig.from_dict(config))

        loaded = load_config(str(dogcats_dir))
        assert loaded.to_dict() == config

    def test_save_creates_directory(self, tmp_path: Path) -> None:
        """Save creates directory if it doesn't exist."""
        dogcats_dir = tmp_path / ".dogcats"
        assert not dogcats_dir.exists()

        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "test"}))

        assert dogcats_dir.exists()
        assert (dogcats_dir / CONFIG_FILENAME).exists()

    def test_save_creates_nested_directory(self, tmp_path: Path) -> None:
        """Save creates nested directories if needed."""
        dogcats_dir = tmp_path / "a" / "b" / ".dogcats"
        assert not dogcats_dir.exists()

        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "test"}))

        assert dogcats_dir.exists()

    def test_string_in_list_typed_key_is_dropped(self, tmp_path: Path) -> None:
        """A scalar string where a list-of-strings is required is dropped.

        Regression for dogcat-4o1p: TOML scalar-where-list values used to be accepted
        without a warning and iterated per character by later code, breaking visibility
        filters and crashing rename-namespace.
        """
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        # Write a config that uses a string for visible_namespaces.
        (dogcats_dir / "config.toml").write_text(
            'namespace = "p"\nvisible_namespaces = "frontend"\n'
        )

        config = load_config(str(dogcats_dir))
        assert "visible_namespaces" not in config
        assert config.get("namespace") == "p"

    def test_int_in_string_typed_key_is_dropped(self, tmp_path: Path) -> None:
        """An int where a string is required is dropped."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.toml").write_text("namespace = 42\n")

        config = load_config(str(dogcats_dir))
        assert "namespace" not in config

    def test_list_of_non_strings_is_dropped(self, tmp_path: Path) -> None:
        """``pinned_namespaces = [1, 2, 3]`` is dropped (must be strings)."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.toml").write_text(
            'namespace = "p"\npinned_namespaces = [1, 2, 3]\n'
        )

        config = load_config(str(dogcats_dir))
        assert "pinned_namespaces" not in config

    def test_string_in_bool_typed_key_is_dropped(self, tmp_path: Path) -> None:
        """``git_tracking = "false"`` is dropped (must be bool).

        Regression for dogcat-22t5: a string here was truthy under the
        old ``bool(config.get(...))`` and set a security-
        sensitive toggle to True without a warning.
        """
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.toml").write_text(
            'namespace = "p"\ngit_tracking = "false"\n'
        )

        config = load_config(str(dogcats_dir))
        assert "git_tracking" not in config

    def test_real_bool_in_bool_typed_key_kept(self, tmp_path: Path) -> None:
        """Genuine ``true`` / ``false`` are kept by the validator."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.toml").write_text(
            'namespace = "p"\ngit_tracking = true\n'
        )

        config = load_config(str(dogcats_dir))
        assert config["git_tracking"] is True

    def test_save_config_is_atomic(self, tmp_path: Path) -> None:
        """A failed write does not truncate or corrupt the existing config.

        Regression for dogcat-1s7e: ``save_config`` used to truncate the file then
        write, so a kill / ENOSPC / power-loss mid-write left an empty TOML — which
        ``_load_toml`` parsed as ``{}`` without a warning, dropping every previously-set
        value.
        """
        from unittest.mock import patch

        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Establish baseline state.
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "original", "x": "y"}),
        )
        config_path = dogcats_dir / CONFIG_FILENAME
        original_bytes = config_path.read_bytes()

        # Force the rename to fail mid-write.
        with (
            patch("os.replace", side_effect=OSError("disk full")),
            pytest.raises(OSError, match="disk full"),
        ):
            save_config(
                str(dogcats_dir), DogcatConfig.from_dict({"namespace": "second"})
            )

        # The file on disk should match the pre-write state — not be
        # truncated or empty.
        assert config_path.read_bytes() == original_bytes
        # No leftover .tmp files in the directory.
        leftovers = [p.name for p in dogcats_dir.iterdir() if ".tmp" in p.name]
        assert leftovers == []

    def test_load_empty_config_file(self, tmp_path: Path) -> None:
        """Loading empty config file returns empty dict."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / CONFIG_FILENAME).write_text("")

        config = load_config(str(dogcats_dir))
        assert config.to_dict() == {}

    def test_load_invalid_toml(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Loading invalid TOML returns empty dict and warns.

        Regression for dogcat-5ctk: a typo in config.toml previously made load_config
        return "all defaults" and log nothing — the user was not told that their
        settings were ignored. Now logs a warning at WARNING level so it is printed with
        LOGLEVEL=WARNING.
        """
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / CONFIG_FILENAME).write_text("this is [not valid toml")

        with caplog.at_level("WARNING", logger="dogcat.config"):
            config = load_config(str(dogcats_dir))
        assert config.to_dict() == {}
        assert any("Failed to parse" in rec.getMessage() for rec in caplog.records), (
            f"Expected parse warning; got {[r.getMessage() for r in caplog.records]}"
        )

    def test_check_toml_parseable_returns_none_on_valid(self, tmp_path: Path) -> None:
        """check_toml_parseable returns None for a valid TOML file."""
        from dogcat.config import check_toml_parseable

        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        path = dogcats_dir / CONFIG_FILENAME
        path.write_text('namespace = "abc"\n')
        assert check_toml_parseable(path) is None

    def test_check_toml_parseable_returns_error_on_invalid(
        self, tmp_path: Path
    ) -> None:
        """check_toml_parseable returns the parse error string on invalid TOML."""
        from dogcat.config import check_toml_parseable

        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        path = dogcats_dir / CONFIG_FILENAME
        path.write_text("this is [not valid toml")
        result = check_toml_parseable(path)
        assert result is not None
        assert result  # non-empty error message

    def test_check_toml_parseable_missing_returns_none(self, tmp_path: Path) -> None:
        """A missing file is not a parse error — existence is a separate check."""
        from dogcat.config import check_toml_parseable

        assert check_toml_parseable(tmp_path / "absent.toml") is None

    def test_save_overwrites_existing(self, tmp_path: Path) -> None:
        """Save overwrites existing config file."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "first"}))
        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "second"}))

        loaded = load_config(str(dogcats_dir))
        assert loaded["namespace"] == "second"

    def test_save_preserves_other_keys(self, tmp_path: Path) -> None:
        """Save preserves other configuration keys."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        config = {
            "namespace": "myapp",
            "custom_setting": "value",
            "nested": {"key": "value"},
        }
        save_config(str(dogcats_dir), DogcatConfig.from_dict(config))

        loaded = load_config(str(dogcats_dir))
        assert loaded.to_dict() == config

    def test_config_file_is_valid_toml(self, tmp_path: Path) -> None:
        """Saved config file is valid TOML."""
        import sys

        if sys.version_info >= (3, 11):
            import tomllib
        else:
            import tomli as tomllib

        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "test"}))

        # Should not raise
        with (dogcats_dir / CONFIG_FILENAME).open("rb") as f:
            parsed = tomllib.load(f)
        assert parsed["namespace"] == "test"


class TestSetGetIssuePrefix:
    """Tests for set_namespace and get_namespace functions."""

    def test_set_and_get_prefix(self, tmp_path: Path) -> None:
        """Set and get prefix roundtrip."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        set_namespace(str(dogcats_dir), "myprefix")
        assert get_namespace(str(dogcats_dir)) == "myprefix"

    def test_set_prefix_creates_config(self, tmp_path: Path) -> None:
        """Setting prefix creates config file if needed."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        set_namespace(str(dogcats_dir), "newprefix")

        assert (dogcats_dir / CONFIG_FILENAME).exists()

    def test_set_prefix_preserves_other_config(self, tmp_path: Path) -> None:
        """Setting prefix preserves other config values."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Save initial config with extra key
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "old", "other_key": "value"}),
        )

        # Update just the prefix
        set_namespace(str(dogcats_dir), "new")

        loaded = load_config(str(dogcats_dir))
        assert loaded["namespace"] == "new"
        assert loaded["other_key"] == "value"

    def test_get_prefix_no_config(self, tmp_path: Path) -> None:
        """Get prefix without config falls back to directory name detection."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Should detect from parent directory name
        prefix = get_namespace(str(dogcats_dir))
        # The prefix should be a non-empty lowercase string derived from parent dir
        assert prefix is not None
        assert len(prefix) > 0
        assert prefix == prefix.lower()

    def test_get_prefix_returns_default_for_root(self, tmp_path: Path) -> None:
        """Get prefix returns default if directory name detection fails."""
        # Create a .dogcats in a directory with an unusable name
        dogcats_dir = tmp_path / "---" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = get_namespace(str(dogcats_dir))
        # Should fall back to default since "---" sanitizes to empty
        assert prefix == DEFAULT_PREFIX

    def test_get_prefix_config_takes_precedence(self, tmp_path: Path) -> None:
        """Config namespace takes precedence over auto-detection."""
        dogcats_dir = tmp_path / "myproject" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        # Set a different prefix than directory name
        set_namespace(str(dogcats_dir), "custom")

        prefix = get_namespace(str(dogcats_dir))
        assert prefix == "custom"  # Not "myproject"


class TestDetectPrefixFromDirectory:
    """Tests for _detect_namespace_from_directory function."""

    def test_detect_from_simple_directory(self, tmp_path: Path) -> None:
        """Detect prefix from simple directory name."""
        dogcats_dir = tmp_path / "myproject" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix == "myproject"

    def test_detect_sanitizes_special_chars(self, tmp_path: Path) -> None:
        """Special characters are sanitized to hyphens."""
        dogcats_dir = tmp_path / "my project!" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        # Trailing hyphen is stripped
        assert prefix == "my-project"

    def test_detect_preserves_hyphens(self, tmp_path: Path) -> None:
        """Hyphens in directory name are preserved."""
        dogcats_dir = tmp_path / "my-cool-project" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix == "my-cool-project"

    def test_detect_lowercases(self, tmp_path: Path) -> None:
        """Directory name is lowercased."""
        dogcats_dir = tmp_path / "MyProject" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix == "myproject"

    def test_detect_strips_leading_trailing_hyphens(self, tmp_path: Path) -> None:
        """Leading/trailing hyphens are stripped."""
        dogcats_dir = tmp_path / "-project-" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix == "project"

    def test_detect_returns_none_for_empty(self, tmp_path: Path) -> None:
        """Returns None if sanitization results in empty string."""
        dogcats_dir = tmp_path / "!!!" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix is None

    def test_detect_transliterates_non_ascii(self, tmp_path: Path) -> None:
        """Non-ASCII names use the same slug policy as the global default store."""
        dogcats_dir = tmp_path / "læring" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = _detect_namespace_from_directory(str(dogcats_dir))
        assert prefix == "laering"


class TestDetectPrefixFromIssues:
    """Tests for _detect_namespace_from_issues function."""

    def test_detect_prefix_from_issues(self, tmp_path: Path) -> None:
        """Detect prefix from existing issues in storage."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Create issues.jsonl with some issues
        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text(
            '{"id": "search-abc", "title": "Issue 1"}\n'
            '{"id": "search-def", "title": "Issue 2"}\n'
            '{"id": "search-ghi", "title": "Issue 3"}\n',
        )

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix == "search"

    def test_detect_most_common_prefix(self, tmp_path: Path) -> None:
        """Detect most common prefix when issues have mixed prefixes."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Create issues.jsonl with mixed prefixes
        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text(
            '{"id": "proj-abc", "title": "Issue 1"}\n'
            '{"id": "proj-def", "title": "Issue 2"}\n'
            '{"id": "proj-ghi", "title": "Issue 3"}\n'
            '{"id": "other-xyz", "title": "Issue 4"}\n',
        )

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix == "proj"

    def test_detect_no_issues_file(self, tmp_path: Path) -> None:
        """Returns None if no issues file exists."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix is None

    def test_detect_empty_issues_file(self, tmp_path: Path) -> None:
        """Returns None if issues file is empty."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "issues.jsonl").write_text("")

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix is None

    def test_detect_skips_invalid_json(self, tmp_path: Path) -> None:
        """Skips invalid JSON lines."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text(
            '{"id": "valid-abc", "title": "Issue 1"}\n'
            "not valid json\n"
            '{"id": "valid-def", "title": "Issue 2"}\n',
        )

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix == "valid"

    def test_detect_skips_issues_without_id(self, tmp_path: Path) -> None:
        """Skips issues without id field."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text(
            '{"id": "myapp-abc", "title": "Issue 1"}\n'
            '{"title": "Issue without id"}\n'
            '{"id": "myapp-def", "title": "Issue 2"}\n',
        )

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix == "myapp"

    def test_detect_skips_issues_without_hyphen(self, tmp_path: Path) -> None:
        """Skips issues with IDs that have no hyphen."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text(
            '{"id": "nohyphen", "title": "Issue 1"}\n'
            '{"id": "valid-abc", "title": "Issue 2"}\n',
        )

        prefix = _detect_namespace_from_issues(str(dogcats_dir))
        assert prefix == "valid"

    def test_detect_from_the_namespace_field(self, tmp_path: Path) -> None:
        """Current records have the namespace in a field of its own (dogcat-3q2q)."""
        from dogcat.models import Issue
        from dogcat.storage import JSONLStorage

        path = tmp_path / ".dogcats" / "issues.jsonl"
        storage = JSONLStorage(str(path), create_dir=True)
        for issue_id, namespace in (("a", "main"), ("b", "main"), ("c", "side")):
            storage.create(Issue(id=issue_id, namespace=namespace, title="x"))

        assert _detect_namespace_from_issues(str(path.parent)) == "main"

    def test_detect_counts_each_live_issue_once(self, tmp_path: Path) -> None:
        """Updates do not add to the count, and deleted issues are left out."""
        from dogcat.models import Issue
        from dogcat.storage import JSONLStorage

        path = tmp_path / ".dogcats" / "issues.jsonl"
        storage = JSONLStorage(str(path), create_dir=True)
        for issue_id, namespace in (
            ("a", "updated"),
            ("b", "main"),
            ("c", "main"),
            ("d", "deleted"),
            ("e", "deleted"),
            ("f", "deleted"),
        ):
            storage.create(Issue(id=issue_id, namespace=namespace, title="x"))
        for title in ("1", "2", "3"):
            storage.update("updated-a", {"title": title})
        for issue_id in ("d", "e", "f"):
            storage.delete(f"deleted-{issue_id}")

        assert _detect_namespace_from_issues(str(path.parent)) == "main"

    def test_detect_skips_lines_that_are_not_issue_records(
        self, tmp_path: Path
    ) -> None:
        """A line with another shape does not stop the detection."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "issues.jsonl").write_text(
            '[1]\n{"id": 5, "title": "x"}\n'
            '{"id": "a", "namespace": "main", "title": "x"}\n',
        )

        assert _detect_namespace_from_issues(str(dogcats_dir)) == "main"


class TestPrefixPrecedence:
    """Tests for prefix resolution precedence."""

    def test_config_over_issues(self, tmp_path: Path) -> None:
        """Config namespace takes precedence over issues detection."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        # Create issues with different prefix
        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text('{"id": "issues-prefix-abc", "title": "Issue 1"}\n')

        # Set different prefix in config
        set_namespace(str(dogcats_dir), "config-prefix")

        prefix = get_namespace(str(dogcats_dir))
        assert prefix == "config-prefix"

    def test_issues_over_directory(self, tmp_path: Path) -> None:
        """The namespace of existing issues takes precedence over directory name."""
        dogcats_dir = tmp_path / "directory-name" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        # Create issues with different prefix
        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text('{"id": "from-issues-abc", "title": "Issue 1"}\n')

        prefix = get_namespace(str(dogcats_dir))
        assert prefix == "from-issues"

    def test_directory_over_default(self, tmp_path: Path) -> None:
        """Directory name takes precedence over default."""
        dogcats_dir = tmp_path / "custom-dir" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        prefix = get_namespace(str(dogcats_dir))
        assert prefix == "custom-dir"
        assert prefix != DEFAULT_PREFIX

    def test_full_precedence_chain(self, tmp_path: Path) -> None:
        """Test full precedence: config > issues > directory > default."""
        dogcats_dir = tmp_path / "dir-prefix" / ".dogcats"
        dogcats_dir.mkdir(parents=True)

        # Step 1: No config, no issues -> directory name
        assert get_namespace(str(dogcats_dir)) == "dir-prefix"

        # Step 2: Add issues -> issues prefix
        issues_file = dogcats_dir / "issues.jsonl"
        issues_file.write_text('{"id": "issues-prefix-abc", "title": "Issue"}\n')
        assert get_namespace(str(dogcats_dir)) == "issues-prefix"

        # Step 3: Add config -> config prefix
        set_namespace(str(dogcats_dir), "config-prefix")
        assert get_namespace(str(dogcats_dir)) == "config-prefix"


class TestMigrateConfigKeys:
    """Tests for migrate_config_keys function."""

    def test_renames_issue_prefix_to_namespace(self) -> None:
        """Renames issue_prefix to namespace."""
        config = DogcatConfig.from_dict({"issue_prefix": "myapp"})
        changed = migrate_config_keys(config)
        assert changed is True
        assert config.to_dict() == {"namespace": "myapp"}

    def test_no_change_when_already_namespace(self) -> None:
        """No change when config already uses namespace."""
        config = DogcatConfig.from_dict({"namespace": "myapp"})
        changed = migrate_config_keys(config)
        assert changed is False
        assert config.to_dict() == {"namespace": "myapp"}

    def test_namespace_is_kept_over_issue_prefix(self) -> None:
        """When both keys exist, namespace is kept and issue_prefix is removed."""
        config = DogcatConfig.from_dict({"namespace": "new", "issue_prefix": "old"})
        changed = migrate_config_keys(config)
        assert changed is True
        assert config.to_dict() == {"namespace": "new"}

    def test_preserves_other_keys(self) -> None:
        """Other config keys are preserved."""
        config = DogcatConfig.from_dict(
            {
                "issue_prefix": "myapp",
                "git_tracking": True,
            }
        )
        changed = migrate_config_keys(config)
        assert changed is True
        assert config.to_dict() == {"namespace": "myapp", "git_tracking": True}

    def test_empty_config(self) -> None:
        """Empty config returns False."""
        config = DogcatConfig.from_dict({})
        changed = migrate_config_keys(config)
        assert changed is False
        assert config.to_dict() == {}


class TestGetIssuePrefixBackwardCompat:
    """Tests for get_namespace backward compatibility with issue_prefix key."""

    def test_reads_legacy_issue_prefix(self, tmp_path: Path) -> None:
        """get_namespace reads legacy issue_prefix key."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir), DogcatConfig.from_dict({"issue_prefix": "legacy"})
        )

        assert get_namespace(str(dogcats_dir)) == "legacy"

    def test_namespace_takes_precedence_over_issue_prefix(self, tmp_path: Path) -> None:
        """Namespace key takes precedence over legacy issue_prefix."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "new", "issue_prefix": "old"}),
        )

        assert get_namespace(str(dogcats_dir)) == "new"


class TestDeprecatedPrefixAliases:
    """The old ``*_prefix`` names remain importable shims for one release."""

    def test_shims_are_the_new_functions(self) -> None:
        """get_issue_prefix/set_issue_prefix/extract_prefix alias the new names."""
        from dogcat import config

        assert config.get_issue_prefix is config.get_namespace
        assert config.set_issue_prefix is config.set_namespace
        assert config.extract_prefix is config.extract_namespace

    def test_shim_still_resolves_namespace(self, tmp_path: Path) -> None:
        """Calling the old name goes through the new implementation."""
        from dogcat.config import get_issue_prefix, set_issue_prefix

        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        set_issue_prefix(str(dogcats_dir), "legacyname")
        assert get_issue_prefix(str(dogcats_dir)) == "legacyname"


class TestParseDogcatrc:
    """Tests for parse_dogcatrc function."""

    def test_absolute_path(self, tmp_path: Path) -> None:
        """Parse .dogcatrc with absolute path."""
        target = tmp_path / "external" / ".dogcats"
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text(str(target) + "\n")

        result = parse_dogcatrc(rc_file)
        assert result == target

    def test_relative_path(self, tmp_path: Path) -> None:
        """Parse .dogcatrc with relative path resolves relative to rc file location."""
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        rc_file = project_dir / DOGCATRC_FILENAME
        rc_file.write_text("subdir/.dogcats\n")

        result = parse_dogcatrc(rc_file)
        assert result == (project_dir / "subdir" / ".dogcats").resolve()

    def test_relative_path_same_dir(self, tmp_path: Path) -> None:
        """Parse .dogcatrc with relative path in same directory."""
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text(".dogcats\n")

        result = parse_dogcatrc(rc_file)
        assert result == (tmp_path / ".dogcats").resolve()

    def test_strips_whitespace(self, tmp_path: Path) -> None:
        """Parse .dogcatrc strips leading/trailing whitespace."""
        target = tmp_path / ".dogcats"
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text(f"  {target}  \n\n")

        result = parse_dogcatrc(rc_file)
        assert result == target

    def test_empty_file_raises(self, tmp_path: Path) -> None:
        """Empty .dogcatrc raises ValueError."""
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text("")

        with pytest.raises(ValueError, match="empty"):
            parse_dogcatrc(rc_file)

    def test_whitespace_only_raises(self, tmp_path: Path) -> None:
        """Whitespace-only .dogcatrc raises ValueError."""
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text("   \n\n  ")

        with pytest.raises(ValueError, match="empty"):
            parse_dogcatrc(rc_file)

    def test_path_traversal_resolves(self, tmp_path: Path) -> None:
        """Path traversal outside project boundary is allowed."""
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        rc_file = project_dir / DOGCATRC_FILENAME
        rc_file.write_text("../.dogcats")

        result = parse_dogcatrc(rc_file)
        assert result == (tmp_path / ".dogcats").resolve()

    def test_absolute_path_outside_project_resolves(self, tmp_path: Path) -> None:
        """Absolute path outside project boundary is allowed."""
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        external_dir = tmp_path / "shared"
        external_dir.mkdir()
        rc_file = project_dir / DOGCATRC_FILENAME
        rc_file.write_text(str(external_dir))

        result = parse_dogcatrc(rc_file)
        assert result == external_dir.resolve()

    def test_relative_path_within_project_works(self, tmp_path: Path) -> None:
        """Relative path within project boundary succeeds."""
        project_dir = tmp_path / "project"
        project_dir.mkdir()
        rc_file = project_dir / DOGCATRC_FILENAME
        rc_file.write_text("subdir/.dogcats")

        result = parse_dogcatrc(rc_file)
        assert result == (project_dir / "subdir" / ".dogcats").resolve()

    def test_unreadable_rc_raises_value_error(self, tmp_path: Path) -> None:
        """An unreadable .dogcatrc raises ValueError, not PermissionError.

        Regression for dogcat-2o1f: ``read_text`` on a chmod-0 file
        raises PermissionError (an OSError, not a ValueError), which
        the call site only caught as ValueError — so every dcat
        invocation crashed with a raw traceback.
        """
        from unittest.mock import patch

        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text(".dogcats")
        with (
            patch.object(Path, "read_text", side_effect=PermissionError("denied")),
            pytest.raises(ValueError, match="Failed to read"),
        ):
            parse_dogcatrc(rc_file)

    def test_embedded_newline_uses_first_line_only(self, tmp_path: Path) -> None:
        """Multi-line .dogcatrc uses the first non-blank line, not the whole text."""
        target = tmp_path / ".dogcats"
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text(f"{target}\n# stray comment line\n")

        result = parse_dogcatrc(rc_file)
        assert result == target

    def test_nul_byte_rejected(self, tmp_path: Path) -> None:
        """An rc file containing a NUL byte raises ValueError."""
        rc_file = tmp_path / DOGCATRC_FILENAME
        rc_file.write_text("/some/path\x00")

        with pytest.raises(ValueError, match="NUL byte"):
            parse_dogcatrc(rc_file)


class TestRepoLocalConfig:
    """Tests for the repo's config.local.toml when using .dogcatrc."""

    def test_load_config_merges_repo_local(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The repo's config.local.toml overrides shared config."""
        # Set up shared .dogcats dir
        shared_dir = tmp_path / "shared" / ".dogcats"
        shared_dir.mkdir(parents=True)
        (shared_dir / "config.toml").write_text('namespace = "shared"\n')
        (shared_dir / "config.local.toml").write_text(
            'visible_namespaces = ["shared"]\n'
        )

        # Set up repo with .dogcatrc
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        (repo_dir / DOGCATRC_FILENAME).write_text(str(shared_dir) + "\n")

        # Set up the repo's local config
        repo_dogcats = repo_dir / ".dogcats"
        repo_dogcats.mkdir()
        (repo_dogcats / "config.local.toml").write_text(
            'namespace = "backend"\nvisible_namespaces = ["backend"]\n'
        )

        monkeypatch.chdir(repo_dir)
        config = load_config(str(shared_dir))
        assert config["namespace"] == "backend"
        assert config["visible_namespaces"] == ["backend"]

    def test_load_config_without_dogcatrc_ignores_repo_local(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without .dogcatrc, the repo's local config is not loaded."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.toml").write_text('namespace = "myproject"\n')

        monkeypatch.chdir(tmp_path)
        config = load_config(str(dogcats_dir))
        assert config["namespace"] == "myproject"

    def test_save_local_config_to_repo_local(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """save_local_config writes to the repo's .dogcats when .dogcatrc exists."""
        shared_dir = tmp_path / "shared" / ".dogcats"
        shared_dir.mkdir(parents=True)
        (shared_dir / "config.toml").write_text('namespace = "shared"\n')

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        (repo_dir / DOGCATRC_FILENAME).write_text(str(shared_dir) + "\n")

        monkeypatch.chdir(repo_dir)
        save_local_config(
            str(shared_dir), DogcatConfig.from_dict({"namespace": "backend"})
        )

        # Should save to the repo's local config, not the shared one
        repo_local = repo_dir / ".dogcats" / "config.local.toml"
        assert repo_local.exists()
        shared_local = shared_dir / "config.local.toml"
        assert not shared_local.exists()

    def test_load_local_config_from_repo_local(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """load_local_config reads from the repo's .dogcats when .dogcatrc exists."""
        shared_dir = tmp_path / "shared" / ".dogcats"
        shared_dir.mkdir(parents=True)
        (shared_dir / "config.local.toml").write_text('namespace = "shared-local"\n')

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        (repo_dir / DOGCATRC_FILENAME).write_text(str(shared_dir) + "\n")

        repo_dogcats = repo_dir / ".dogcats"
        repo_dogcats.mkdir()
        (repo_dogcats / "config.local.toml").write_text('namespace = "backend"\n')

        monkeypatch.chdir(repo_dir)
        config = load_local_config(str(shared_dir))
        assert config["namespace"] == "backend"

    def test_load_local_config_falls_back_to_shared(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without .dogcatrc, load_local_config reads from shared dir."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "config.local.toml").write_text('namespace = "local"\n')

        monkeypatch.chdir(tmp_path)
        config = load_local_config(str(dogcats_dir))
        assert config["namespace"] == "local"


class TestGetNamespaceFilter:
    """Tests for get_namespace_filter function."""

    def test_no_config_returns_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No visible/hidden config outside .dogcatrc context → no filtering."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "a"}))

        monkeypatch.chdir(tmp_path)
        result = get_namespace_filter(str(dogcats_dir))
        assert result is None

    def test_visible_namespaces_allows_primary_and_listed(self, tmp_path: Path) -> None:
        """visible_namespaces = ["b"] with primary "a" → allows "a" and "b"."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "visible_namespaces": ["b"]}),
        )

        ns_filter = get_namespace_filter(str(dogcats_dir))
        assert ns_filter is not None
        assert ns_filter("a") is True
        assert ns_filter("b") is True
        assert ns_filter("c") is False

    def test_hidden_namespaces_blocks_listed(self, tmp_path: Path) -> None:
        """hidden_namespaces = ["b"] → blocks "b", allows everything else."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "hidden_namespaces": ["b"]}),
        )

        ns_filter = get_namespace_filter(str(dogcats_dir))
        assert ns_filter is not None
        assert ns_filter("a") is True
        assert ns_filter("b") is False
        assert ns_filter("c") is True

    def test_primary_always_visible_even_if_hidden(self, tmp_path: Path) -> None:
        """Primary namespace is always visible even if in hidden_namespaces."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "hidden_namespaces": ["a", "b"]}),
        )

        ns_filter = get_namespace_filter(str(dogcats_dir))
        assert ns_filter is not None
        assert ns_filter("a") is True
        assert ns_filter("b") is False

    def test_explicit_namespace_overrides_config(self, tmp_path: Path) -> None:
        """explicit_namespace overrides config settings."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "visible_namespaces": ["b"]}),
        )

        ns_filter = get_namespace_filter(str(dogcats_dir), explicit_namespace="c")
        assert ns_filter is not None
        assert ns_filter("c") is True
        assert ns_filter("a") is False
        assert ns_filter("b") is False

    def test_empty_visible_list_returns_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Empty visible_namespaces outside .dogcatrc context → no filtering."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "visible_namespaces": []}),
        )

        monkeypatch.chdir(tmp_path)
        result = get_namespace_filter(str(dogcats_dir))
        assert result is None

    def test_empty_hidden_list_returns_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Empty hidden_namespaces outside .dogcatrc context → no filtering."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "a", "hidden_namespaces": []}),
        )

        monkeypatch.chdir(tmp_path)
        result = get_namespace_filter(str(dogcats_dir))
        assert result is None

    def test_dogcatrc_context_defaults_to_primary_namespace(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """In .dogcatrc context without visible/hidden config, filter to primary."""
        # Set up shared .dogcats dir
        shared_dogcats = tmp_path / "shared" / ".dogcats"
        shared_dogcats.mkdir(parents=True)
        save_config(
            str(shared_dogcats), DogcatConfig.from_dict({"namespace": "myrepo"})
        )

        # Set up repo dir with .dogcatrc pointing to shared dir
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        (repo_dir / DOGCATRC_FILENAME).write_text(str(shared_dogcats))

        monkeypatch.chdir(repo_dir)

        ns_filter = get_namespace_filter(str(shared_dogcats))
        assert ns_filter is not None
        assert ns_filter("myrepo") is True
        assert ns_filter("other") is False

    def test_dogcatrc_context_with_visible_uses_visible(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """In .dogcatrc context with visible_namespaces, use that config."""
        shared_dogcats = tmp_path / "shared" / ".dogcats"
        shared_dogcats.mkdir(parents=True)
        save_config(
            str(shared_dogcats),
            DogcatConfig.from_dict(
                {"namespace": "a", "visible_namespaces": ["b", "c"]}
            ),
        )

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        (repo_dir / DOGCATRC_FILENAME).write_text(str(shared_dogcats))

        monkeypatch.chdir(repo_dir)

        ns_filter = get_namespace_filter(str(shared_dogcats))
        assert ns_filter is not None
        assert ns_filter("a") is True
        assert ns_filter("b") is True
        assert ns_filter("c") is True
        assert ns_filter("d") is False

    def test_no_dogcatrc_no_config_returns_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without .dogcatrc and without visible/hidden config, no filtering."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "a"}))

        monkeypatch.chdir(tmp_path)

        result = get_namespace_filter(str(dogcats_dir))
        assert result is None


class TestResolveDogcatsPath:
    """Tests for _resolve_dogcats_path and subdirectory namespace resolution."""

    def test_returns_existing_dir_unchanged(self, tmp_path: Path) -> None:
        """When dogcats_dir already exists, return it directly."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        assert _resolve_dogcats_path(str(dogcats_dir)) == str(dogcats_dir)

    def test_walks_up_to_find_parent_dogcats(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When CWD is a subfolder, resolve walks up to find parent .dogcats."""
        # Create project structure: project/.dogcats/ and project/subfolder/
        project_dir = tmp_path / "my-project"
        project_dir.mkdir()
        dogcats_dir = project_dir / ".dogcats"
        dogcats_dir.mkdir()
        subfolder = project_dir / "subfolder"
        subfolder.mkdir()

        # Simulate running from the subfolder
        monkeypatch.chdir(subfolder)

        resolved = _resolve_dogcats_path(".dogcats")
        assert resolved == str(dogcats_dir)

    def test_get_issue_prefix_from_subfolder_uses_parent_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """get_namespace from subfolder uses parent namespace."""
        # Create project with configured namespace
        project_dir = tmp_path / "my-project"
        project_dir.mkdir()
        dogcats_dir = project_dir / ".dogcats"
        dogcats_dir.mkdir()
        set_namespace(str(dogcats_dir), "my-project")

        # Create a subfolder and cd into it
        subfolder = project_dir / "horse"
        subfolder.mkdir()
        monkeypatch.chdir(subfolder)

        # Should resolve to parent's namespace, NOT "horse"
        prefix = get_namespace(".dogcats")
        assert prefix == "my-project"

    def test_get_issue_prefix_from_subfolder_detects_dir_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Without config, get_namespace from subfolder uses parent dir name."""
        project_dir = tmp_path / "cool-project"
        project_dir.mkdir()
        dogcats_dir = project_dir / ".dogcats"
        dogcats_dir.mkdir()

        subfolder = project_dir / "horse"
        subfolder.mkdir()
        monkeypatch.chdir(subfolder)

        # Should detect "cool-project" (parent of .dogcats), NOT "horse"
        prefix = get_namespace(".dogcats")
        assert prefix == "cool-project"

    def test_get_issue_prefix_from_nested_subfolder(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """get_namespace works from deeply nested subfolders."""
        project_dir = tmp_path / "my-project"
        project_dir.mkdir()
        dogcats_dir = project_dir / ".dogcats"
        dogcats_dir.mkdir()
        set_namespace(str(dogcats_dir), "my-project")

        # Create nested subfolder structure
        nested = project_dir / "src" / "lib" / "deep"
        nested.mkdir(parents=True)
        monkeypatch.chdir(nested)

        prefix = get_namespace(".dogcats")
        assert prefix == "my-project"

    def test_falls_back_to_cwd_name_when_no_dogcats_found(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """When no .dogcats exists anywhere, uses CWD name as prefix."""
        # Create a directory with no .dogcats anywhere above
        isolated = tmp_path / "no-dogcats" / "my-app"
        isolated.mkdir(parents=True)
        monkeypatch.chdir(isolated)

        # Falls through to _detect_namespace_from_directory which uses CWD name
        prefix = get_namespace(".dogcats")
        assert prefix == "my-app"


class TestLocalConfig:
    """Tests for config.local.toml support."""

    def test_get_local_config_path(self, tmp_path: Path) -> None:
        """Returns path to config.local.toml."""
        result = get_local_config_path(str(tmp_path))
        assert result == tmp_path / LOCAL_CONFIG_FILENAME

    def test_load_local_config_missing(self, tmp_path: Path) -> None:
        """Loading nonexistent local config returns empty dict."""
        config = load_local_config(str(tmp_path / ".dogcats"))
        assert config.to_dict() == {}

    def test_save_and_load_local_config(self, tmp_path: Path) -> None:
        """Save and load local config roundtrip."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_local_config(
            str(dogcats_dir), DogcatConfig.from_dict({"disable_legend_colors": True})
        )
        loaded = load_local_config(str(dogcats_dir))
        assert loaded.to_dict() == {"disable_legend_colors": True}

    def test_load_config_merges_local(self, tmp_path: Path) -> None:
        """load_config merges config.local.toml on top of config.toml."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(
            str(dogcats_dir),
            DogcatConfig.from_dict({"namespace": "myproject", "git_tracking": True}),
        )
        save_local_config(
            str(dogcats_dir), DogcatConfig.from_dict({"disable_legend_colors": True})
        )

        config = load_config(str(dogcats_dir))
        assert config["namespace"] == "myproject"
        assert config["git_tracking"] is True
        assert config["disable_legend_colors"] is True

    def test_local_overrides_shared(self, tmp_path: Path) -> None:
        """Local config values override shared config values."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(
            str(dogcats_dir), DogcatConfig.from_dict({"namespace": "shared-ns"})
        )
        save_local_config(
            str(dogcats_dir), DogcatConfig.from_dict({"namespace": "local-ns"})
        )

        config = load_config(str(dogcats_dir))
        assert config["namespace"] == "local-ns"

    def test_load_shared_config_ignores_local(self, tmp_path: Path) -> None:
        """load_shared_config returns only config.toml values."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(
            str(dogcats_dir), DogcatConfig.from_dict({"namespace": "myproject"})
        )
        save_local_config(
            str(dogcats_dir), DogcatConfig.from_dict({"disable_legend_colors": True})
        )

        config = load_shared_config(str(dogcats_dir))
        assert config["namespace"] == "myproject"
        assert "disable_legend_colors" not in config

    def test_set_issue_prefix_does_not_persist_local(self, tmp_path: Path) -> None:
        """set_namespace writes to config.toml without persisting local values."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_local_config(
            str(dogcats_dir), DogcatConfig.from_dict({"disable_legend_colors": True})
        )
        set_namespace(str(dogcats_dir), "myproject")

        # config.toml should NOT have disable_legend_colors
        shared = load_shared_config(str(dogcats_dir))
        assert shared["namespace"] == "myproject"
        assert "disable_legend_colors" not in shared

        # But merged config should have both
        merged = load_config(str(dogcats_dir))
        assert merged["namespace"] == "myproject"
        assert merged["disable_legend_colors"] is True

    def test_local_config_invalid_toml(self, tmp_path: Path) -> None:
        """Invalid local config TOML is ignored gracefully."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(
            str(dogcats_dir), DogcatConfig.from_dict({"namespace": "myproject"})
        )
        (dogcats_dir / LOCAL_CONFIG_FILENAME).write_text("this is [not valid")

        config = load_config(str(dogcats_dir))
        assert config.to_dict() == {"namespace": "myproject"}


class TestDogcatConfig:
    """Tests for the typed DogcatConfig wrapper (dogcat-4qyv)."""

    def test_from_dict_routes_known_and_unknown_keys(self) -> None:
        """Known keys are stored as attributes; unknown keys are stored in extra."""
        cfg = DogcatConfig.from_dict(
            {"namespace": "proj", "git_tracking": True, "future_key": "keep"}
        )
        assert cfg.namespace == "proj"
        assert cfg.git_tracking is True
        assert cfg.extra == {"future_key": "keep"}

    def test_to_dict_omits_unset_known_keys(self) -> None:
        """A known key left as None is not emitted (absent stays absent)."""
        cfg = DogcatConfig(namespace="proj")
        assert cfg.to_dict() == {"namespace": "proj"}
        assert "git_tracking" not in cfg.to_dict()

    def test_to_dict_emits_explicit_false(self) -> None:
        """An explicitly-set falsey bool is preserved (only None is dropped)."""
        cfg = DogcatConfig(git_tracking=False)
        assert cfg.to_dict() == {"git_tracking": False}

    def test_roundtrip_preserves_forward_compat_keys(self) -> None:
        """from_dict -> to_dict is value-preserving, including unknown keys.

        This is the core dogcat-4qyv guarantee: a load -> mutate -> save cycle
        must not drop keys a newer dcat version wrote.
        """
        raw = {
            "namespace": "proj",
            "visible_namespaces": ["a", "b"],
            "some_future_setting": {"nested": 1},
        }
        assert DogcatConfig.from_dict(raw).to_dict() == raw

    def test_mutate_then_to_dict_keeps_extra(self) -> None:
        """Mutating a known attribute leaves forward-compat keys intact."""
        cfg = DogcatConfig.from_dict({"issue_prefix": "old", "future_key": "keep"})
        cfg.namespace = "new"
        cfg.issue_prefix = None
        assert cfg.to_dict() == {"namespace": "new", "future_key": "keep"}

    def test_mapping_getitem_setitem_delitem(self) -> None:
        """The mapping dunders route known keys to attrs, others to extra."""
        cfg = DogcatConfig()
        cfg["namespace"] = "proj"
        cfg["custom"] = "x"
        assert cfg["namespace"] == "proj"
        assert cfg.namespace == "proj"
        assert cfg["custom"] == "x"
        assert cfg.extra == {"custom": "x"}
        del cfg["namespace"]
        assert cfg.namespace is None
        assert "namespace" not in cfg

    def test_contains_treats_none_known_key_as_absent(self) -> None:
        """`key in cfg` matches the old dict semantics (present iff set)."""
        cfg = DogcatConfig(namespace="proj")
        assert "namespace" in cfg
        assert "git_tracking" not in cfg

    def test_getitem_raises_keyerror_for_unset_known_key(self) -> None:
        """Indexing an unset known key raises KeyError, like a dict miss."""
        cfg = DogcatConfig()
        with pytest.raises(KeyError):
            _ = cfg["namespace"]

    def test_get_returns_default_for_missing(self) -> None:
        """get() falls back to the default for absent keys."""
        cfg = DogcatConfig()
        assert cfg.get("git_tracking", True) is True
        assert cfg.get("namespace") is None

    def test_keys_and_items_and_unpacking(self) -> None:
        """keys()/items()/`**cfg` contain only the set values."""
        cfg = DogcatConfig.from_dict({"namespace": "proj", "custom": "x"})
        assert set(cfg.keys()) == {"namespace", "custom"}
        assert dict(cfg.items()) == {"namespace": "proj", "custom": "x"}
        assert {**cfg} == {"namespace": "proj", "custom": "x"}


class TestConfigCaching:
    """Per-process memos in config.py (dogcat-2s9r, dogcat-48ti).

    Each test relies on the autouse ``_clear_config_caches`` fixture in conftest, so a
    memo from one test is never read by the next.
    """

    def test_repeated_loads_parse_each_file_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Four load_config calls parse config.toml once."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / CONFIG_FILENAME).write_text('namespace = "proj"\n')

        parsed: list[str] = []
        real_parse = config_module._parse_toml

        def counting_parse(path: Path) -> dict[str, object]:
            parsed.append(str(path))
            return real_parse(path)

        monkeypatch.setattr(config_module, "_parse_toml", counting_parse)

        for _ in range(4):
            assert load_config(str(dogcats_dir)).namespace == "proj"

        assert parsed.count(str(dogcats_dir / CONFIG_FILENAME)) == 1

    def test_save_config_then_load_returns_new_value(self, tmp_path: Path) -> None:
        """A read that follows a write in the same process returns the new value."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        save_config(str(dogcats_dir), DogcatConfig(namespace="before"))
        assert load_config(str(dogcats_dir)).namespace == "before"

        save_config(str(dogcats_dir), DogcatConfig(namespace="after"))
        assert load_config(str(dogcats_dir)).namespace == "after"

    def test_save_local_config_then_load_returns_new_value(
        self, tmp_path: Path
    ) -> None:
        """config.local.toml writes invalidate the merged read too."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(str(dogcats_dir), DogcatConfig(namespace="shared"))

        assert load_config(str(dogcats_dir)).namespace == "shared"

        save_local_config(str(dogcats_dir), DogcatConfig(namespace="local"))
        assert load_config(str(dogcats_dir)).namespace == "local"

    def test_set_namespace_is_visible_to_get_namespace(self, tmp_path: Path) -> None:
        """set_namespace invalidates whatever get_namespace read before it."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()

        set_namespace(str(dogcats_dir), "first")
        assert get_namespace(str(dogcats_dir)) == "first"

        set_namespace(str(dogcats_dir), "second")
        assert get_namespace(str(dogcats_dir)) == "second"

    def test_external_edit_is_picked_up(self, tmp_path: Path) -> None:
        """An edit by another process is returned by the next read (TUI/web case).

        ``os.utime`` moves the mtime forward explicitly so the assertion does
        not depend on the filesystem's timestamp granularity.
        """
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        config_path = dogcats_dir / CONFIG_FILENAME
        config_path.write_text('namespace = "old"\n')

        assert load_config(str(dogcats_dir)).namespace == "old"

        config_path.write_text('namespace = "edited"\n')
        stat = config_path.stat()
        os.utime(config_path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))

        assert load_config(str(dogcats_dir)).namespace == "edited"

    def test_cached_payload_survives_caller_mutation(self, tmp_path: Path) -> None:
        """Mutating a returned list must not corrupt the next read."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        save_config(
            str(dogcats_dir),
            DogcatConfig(namespace="proj", visible_namespaces=["a", "b"]),
        )

        first = load_config(str(dogcats_dir))
        assert first.visible_namespaces is not None
        first.visible_namespaces.append("intruder")

        second = load_config(str(dogcats_dir))
        assert second.visible_namespaces == ["a", "b"]

    def test_walkup_boundary_forks_git_once(self, tmp_path: Path) -> None:
        """Repeated boundary lookups for one directory fork git once."""
        from dogcat.config import get_rc_walkup_boundary

        repo = tmp_path / "repo"
        repo.mkdir()
        calls: list[list[str]] = []
        completed = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": str(repo) + "\n"},
        )()

        def fake_run(argv: list[str], **_kwargs: object) -> object:
            calls.append(argv)
            return completed

        with patch("subprocess.run", side_effect=fake_run):
            for _ in range(4):
                assert get_rc_walkup_boundary(repo) == repo.resolve()

        assert len(calls) == 1

    def test_walkup_boundary_is_per_directory(self, tmp_path: Path) -> None:
        """A different start directory is a separate lookup, not a memo hit."""
        from dogcat.config import get_rc_walkup_boundary

        one = tmp_path / "one"
        two = tmp_path / "two"
        one.mkdir()
        two.mkdir()

        def result_for(top: Path) -> object:
            return type(
                "CompletedProcess",
                (),
                {"returncode": 0, "stdout": str(top) + "\n"},
            )()

        with patch("subprocess.run", return_value=result_for(one)):
            assert get_rc_walkup_boundary(one) == one.resolve()
        with patch("subprocess.run", return_value=result_for(two)):
            assert get_rc_walkup_boundary(two) == two.resolve()

    def test_namespace_detection_reads_the_store_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Repeated get_namespace calls parse issues.jsonl once."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        (dogcats_dir / "issues.jsonl").write_text(
            '{"id": "detected-a1b", "title": "x", "status": "open"}\n'
        )

        scans: list[str] = []
        real_scan = config_module._scan_namespace_from_issues

        def counting_scan(path: Path) -> str | None:
            scans.append(str(path))
            return real_scan(path)

        monkeypatch.setattr(config_module, "_scan_namespace_from_issues", counting_scan)

        for _ in range(3):
            assert get_namespace(str(dogcats_dir)) == "detected"

        assert len(scans) == 1

    def test_namespace_detection_reruns_after_the_store_changes(
        self, tmp_path: Path
    ) -> None:
        """Appending an issue re-detects rather than serving the old prefix."""
        dogcats_dir = tmp_path / ".dogcats"
        dogcats_dir.mkdir()
        issues = dogcats_dir / "issues.jsonl"
        issues.write_text('{"id": "alpha-a1b", "title": "x", "status": "open"}\n')

        assert get_namespace(str(dogcats_dir)) == "alpha"

        with issues.open("a") as f:
            f.write('{"id": "beta-c2d", "title": "y", "status": "open"}\n')
            f.write('{"id": "beta-e3f", "title": "z", "status": "open"}\n')

        assert get_namespace(str(dogcats_dir)) == "beta"
