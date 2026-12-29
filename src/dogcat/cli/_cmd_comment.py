"""Comment command for dogcat CLI."""

from __future__ import annotations

from typing import Any

import meteorjson as orjson
import typer

from ._branch import with_branch
from ._completions import complete_comment_actions, complete_issue_ids
from ._helpers import (
    get_default_operator,
    get_storage,
    read_stdin_options,
    with_ns_shim,
)
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    DogcatsDirOpt,
    JsonOpt,
)


def register(app: typer.Typer) -> None:
    """Register comment commands."""

    @app.command()
    @with_ns_shim
    @with_branch
    def comment(
        issue_id: str = typer.Argument(
            ...,
            help="Issue ID",
            autocompletion=complete_issue_ids,
        ),
        action: str = typer.Argument(
            ...,
            help="Action: add, list, or delete",
            autocompletion=complete_comment_actions,
        ),
        text: str = typer.Option(
            None,
            "--text",
            "-t",
            "-m",
            help=(
                "Comment text (for add; - reads stdin)."
                " -m is accepted as a git-style alias."
            ),
        ),
        comment_id: str = typer.Option(
            None,
            "--comment-id",
            "-c",
            help="Comment ID (for delete)",
        ),
        author: str = typer.Option(
            None,
            "--by",
            help="Who added or deleted the comment (default: auto-detected)",
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Manage issue comments.

        Actions:
        - add: Add a comment to an issue
        - list: List all comments for an issue
        - delete: Delete a comment
        """
        set_json(json_output)
        try:
            from dogcat.models import Comment, Issue

            storage = get_storage(dogcats_dir)
            issue = storage.get(issue_id)

            if not issue:
                echo_error(f"Issue {issue_id} not found")
                raise typer.Exit(1)

            if action == "add":
                comment_text = read_stdin_options({"--text": text})["--text"]
                if not comment_text:
                    echo_error("--text is required for add action")
                    raise typer.Exit(1)

                from dogcat.idgen import next_comment_id

                comment_author = author or get_default_operator()

                def _add(current: Issue) -> dict[str, Any]:
                    new_comment = Comment(
                        id=next_comment_id(
                            current.full_id, (c.id for c in current.comments)
                        ),
                        issue_id=current.full_id,
                        author=comment_author,
                        text=comment_text,
                    )
                    return {
                        "comments": [*current.comments, new_comment],
                        "updated_by": comment_author,
                    }

                issue = storage.update_with(issue_id, _add)

                if is_json():
                    from dogcat.models import issue_to_dict

                    typer.echo(orjson.dumps(issue_to_dict(issue)).decode())
                else:
                    typer.echo(f"✓ Added comment {issue.comments[-1].id}")

            elif action == "list":
                if is_json():
                    output = [
                        {
                            "id": c.id,
                            "author": c.author,
                            "text": c.text,
                            "created_at": c.created_at.isoformat(),
                        }
                        for c in issue.comments
                    ]
                    typer.echo(orjson.dumps(output).decode())
                elif not issue.comments:
                    typer.echo("No comments")
                else:
                    for comment in issue.comments:
                        ts = comment.created_at.isoformat()
                        typer.echo(f"[{comment.id}] {comment.author} ({ts})")
                        typer.echo(f"  {comment.text}")

            elif action == "delete":
                if not comment_id:
                    echo_error("--comment-id is required for delete action")
                    raise typer.Exit(1)

                matches: list[Comment] = []
                deleted_by = author or get_default_operator()

                # An older ``comment add`` could reuse a deleted number, so older
                # stores may contain two comments with one id. Remove the oldest
                # and print a warning, rather than picking one without a message or
                # removing every comment that shares the id.
                def _delete(current: Issue) -> dict[str, Any]:
                    matches.extend(c for c in current.comments if c.id == comment_id)
                    if not matches:
                        msg = f"Comment {comment_id} not found"
                        raise ValueError(msg)
                    return {
                        "comments": [
                            c for c in current.comments if c is not matches[0]
                        ],
                        "updated_by": deleted_by,
                    }

                storage.update_with(issue_id, _delete)

                typer.echo(f"✓ Deleted comment {comment_id}")
                if len(matches) > 1:
                    remaining = len(matches) - 1
                    typer.echo(
                        f"Warning: {len(matches)} comments shared id {comment_id}; "
                        f"deleted the oldest, {remaining} still use it. "
                        "Run the same delete again to remove the next.",
                        err=True,
                    )

            else:
                echo_error(f"Unknown action '{action}'")
                typer.echo("Valid actions: add, list, delete", err=True)
                raise typer.Exit(1)

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)
