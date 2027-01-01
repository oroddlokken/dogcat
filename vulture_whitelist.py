"""Vulture whitelist — false positives that should not be flagged as dead code."""

# _make_alias() sets these dunder attrs so Typer/inspect can read them
wrapper.__signature__  # type: ignore[name-defined]  # noqa: B018
wrapper.__doc__  # type: ignore[name-defined]  # noqa: B018
wrapper.__annotations__  # type: ignore[name-defined]  # noqa: B018

# Textual TUI framework uses these via introspection
TITLE  # type: ignore[name-defined]  # noqa: B018
BINDINGS  # type: ignore[name-defined]  # noqa: B018
CSS  # type: ignore[name-defined]  # noqa: B018
compose  # type: ignore[name-defined]  # noqa: B018
on_mount  # type: ignore[name-defined]  # noqa: B018
on_button_pressed  # type: ignore[name-defined]  # noqa: B018
action_save  # type: ignore[name-defined]  # noqa: B018
action_refresh  # type: ignore[name-defined]  # noqa: B018
on_input_changed  # type: ignore[name-defined]  # noqa: B018
on_option_list_option_selected  # type: ignore[name-defined]  # noqa: B018
ENABLE_COMMAND_PALETTE  # type: ignore[name-defined]  # noqa: B018
_get_dom_base  # type: ignore[name-defined]  # noqa: B018
DEFAULT_CSS  # type: ignore[name-defined]  # noqa: B018
on_resize  # type: ignore[name-defined]  # noqa: B018
on_input_submitted  # type: ignore[name-defined]  # noqa: B018
on_option_list_option_highlighted  # type: ignore[name-defined]  # noqa: B018
on_issue_detail_panel_saved  # type: ignore[name-defined]  # noqa: B018
on_issue_detail_panel_cancelled  # type: ignore[name-defined]  # noqa: B018
on_issue_detail_panel_edit_mode_changed  # type: ignore[name-defined]  # noqa: B018
action_escape  # type: ignore[name-defined]  # noqa: B018
action_quit  # type: ignore[name-defined]  # noqa: B018
action_refresh_from_search  # type: ignore[name-defined]  # noqa: B018
action_focus_list  # type: ignore[name-defined]  # noqa: B018
action_dismiss_picker  # type: ignore[name-defined]  # noqa: B018

# Attributes set on Textual's Input, which reads them itself
_.placeholder  # type: ignore[name-defined]  # noqa: B018
_._value  # type: ignore[name-defined]  # noqa: B018

# Module-level __getattr__ (PEP 562): Python calls it for the lazy re-exports
__getattr__  # type: ignore[name-defined]  # noqa: B018

# Built-in link types that a store can contain; the code reads them by value
DUPLICATES  # type: ignore[name-defined]  # noqa: B018
DEPENDS_ON  # type: ignore[name-defined]  # noqa: B018

# Documents the known keys of Issue.metadata
IssueMetadata  # type: ignore[name-defined]  # noqa: B018

# Typer CLI commands registered via decorators inside register() functions
config_set  # type: ignore[name-defined]  # noqa: B018
config_get  # type: ignore[name-defined]  # noqa: B018
config_list  # type: ignore[name-defined]  # noqa: B018
config_keys  # type: ignore[name-defined]  # noqa: B018
git_guide  # type: ignore[name-defined]  # noqa: B018
git_check  # type: ignore[name-defined]  # noqa: B018
git_setup  # type: ignore[name-defined]  # noqa: B018
git_merge_driver  # type: ignore[name-defined]  # noqa: B018

# Typer CLI option parameter used as --opinionated flag
opinionated  # type: ignore[name-defined]  # noqa: B018

# Hidden `dcat prime --inbox` flag, accepted and ignored for old hooks
inbox  # type: ignore[name-defined]  # noqa: B018

# Dynamically set on copied Typer parameter defaults in _make_alias()
_.help  # type: ignore[name-defined]  # noqa: B018

# Mock setup in tests — .return_value / .side_effect configure mock behavior
_.return_value  # type: ignore[name-defined]  # noqa: B018
_.side_effect  # type: ignore[name-defined]  # noqa: B018
_.__str__  # type: ignore[name-defined]  # noqa: B018

# The templates of dcat web read these
state_text  # type: ignore[name-defined]  # noqa: B018
fold_subtasks  # type: ignore[name-defined]  # noqa: B018
has_side  # type: ignore[name-defined]  # noqa: B018
details  # type: ignore[name-defined]  # noqa: B018
_.blocked_by  # type: ignore[name-defined]  # noqa: B018
_.named_state  # type: ignore[name-defined]  # noqa: B018
_.badges  # type: ignore[name-defined]  # noqa: B018
legend  # type: ignore[name-defined]  # noqa: B018

# http.server and socketserver call these on the error server of dcat web --reload
do_GET  # type: ignore[name-defined]  # noqa: B018
log_message  # type: ignore[name-defined]  # noqa: B018
handle_error  # type: ignore[name-defined]  # noqa: B018
client_address  # type: ignore[name-defined]  # noqa: B018

# Flask calls this for every url_for
add_version  # type: ignore[name-defined]  # noqa: B018

# pytest calls these hooks in tests/conftest.py
pytest_addoption  # type: ignore[name-defined]  # noqa: B018
pytest_collection_modifyitems  # type: ignore[name-defined]  # noqa: B018

# Fields of Costs in tests/test_command_costs.py, which the test compares as a whole
_.issues_built  # type: ignore[name-defined]  # noqa: B018
_.fsyncs  # type: ignore[name-defined]  # noqa: B018
_.git_processes  # type: ignore[name-defined]  # noqa: B018

# For annotations that are strings
T  # type: ignore[name-defined]  # noqa: B018
Browser  # type: ignore[name-defined]  # noqa: B018
ConsoleMessage  # type: ignore[name-defined]  # noqa: B018
