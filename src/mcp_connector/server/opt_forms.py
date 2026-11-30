"""The optional Forms tools behind ``NC_MCP_FORMS``: the browse and the one create."""

from typing import Annotated, Literal

from mcp.server.mcpserver import Context
from pydantic import BaseModel, Field

from .. import deps
from ..tools import forms
from . import CREATE_ONLY, READ_ONLY, compact, graceful, mcp


class FormQuestion(BaseModel):
    """One question of the form to create."""

    type: Literal[
        "short",
        "long",
        "multiple",
        "multiple_unique",
        "dropdown",
        "date",
        "linearscale",
        "file",
    ]
    text: str
    # Strict on purpose: a string must never reach the bool() coercion of the tool layer,
    # where "false" would read as True (Task 3 review, ruling 6).
    required: bool = Field(default=False, strict=True)
    options: list[str] = Field(
        default=[], description="Choices of multiple, multiple_unique and dropdown"
    )
    name: str = Field(
        default="", description="Technical name returned with each answer, up to 1024 characters"
    )


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def forms_browse(
    form_id: Annotated[int | None, Field(description="Form id; omit to list forms")] = None,
    submissions: Annotated[bool, Field(description="true: submissions of form_id")] = False,
    limit: Annotated[int, Field(ge=1, le=200, description="Submissions per page")] = 50,
    offset: Annotated[int, Field(ge=0, description="Submissions to skip")] = 0,
    ctx: Context | None = None,
) -> str:
    """List the forms of this account, read one form with its questions and options, or
    page through its submissions. Submissions need the right to see the results of the form."""
    return compact(
        await forms.browse(
            deps.resolve_clients(ctx),
            form_id=form_id,
            submissions=submissions,
            limit=limit,
            offset=offset,
        )
    )


@mcp.tool(annotations=CREATE_ONLY, structured_output=False)
@graceful
async def forms_create(
    title: Annotated[str, Field(description="Form title, up to 256 characters")],
    questions: Annotated[list[FormQuestion], Field(description="1 to 50 questions, in order")],
    description: Annotated[str, Field(description="Text shown under the title")] = "",
    ctx: Context | None = None,
) -> str:
    """Create a new form with its questions in Nextcloud Forms. The form starts unshared:
    its owner reviews and publishes it in the Forms app. A timeout does not mean nothing was
    created: check with forms_browse before calling again."""
    return compact(
        await forms.create(
            deps.resolve_clients(ctx),
            title=title,
            description=description,
            questions=[question.model_dump() for question in questions],
        )
    )
