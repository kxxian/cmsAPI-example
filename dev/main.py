import json
from typing import Any, Dict
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from pydantic import Field, ValidationError, create_model

app = FastAPI()

# CONTENT_MODELS = {
#     "blog_post": {
#         "title": (
#             str,
#             Field(
#                 ...,
#                 min_length=3,
#                 max_length=100,
#             ),
#         ),
#         "author_id": (int, ...),
#         "tags": (list[str] | None, None),
#     },
#     "author_profile": {
#         "full_name": (str, ...),
#         "biography": (
#             str,
#             Field(
#                 ...,
#                 max_length=500,
#             ),
#         ),
#     },
# }

with open("models.json", "r") as file:
    CONTENT_MODELS = json.load(file)


def build_model_fields(model_definition: dict):
    TYPE_MAPPING = {
        "string": str,
        "integer": int,
        "list[string]": list[str],
    }

    fields = {}
    for field_name, field_info in model_definition.items():
        python_type = TYPE_MAPPING[field_info["type"]]
        required = field_info["required"]
        default = ... if required else None
        field = Field(
            default,
            min_length=field_info.get("min_length"),
            max_length=field_info.get("max_length"),
        )
        fields[field_name] = (
            python_type,
            field,
        )
    return fields


def get_content_entry_model(model_id: str):
    model_definition = CONTENT_MODELS.get(model_id)
    if model_definition is None:
        raise HTTPException(
            status_code=404,
            detail=f"Condent model '{model_id}' not found",
        )
    model_name = "".join(word.capitalize() for word in model_id.split("_"))
    model_fields = build_model_fields(model_definition)
    model_fields["entry_id"] = (
        UUID,
        Field(default_factory=uuid4),
    )
    return create_model(model_name, **model_fields)


@app.post("/entries/{model_id}")
async def create_entry(model_id: str, request: Request):
    DynamicModel = get_content_entry_model(model_id)
    body = await request.json()
    try:
        validated_data = DynamicModel.model_validate(body)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors())
    return {
        "message": "Content entry created successfully!",
        "model_id": model_id,
        "data": validated_data.model_dump(),
    }
