"""Explicit public and upstream contracts; no clinical data or clinical decisions."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

PatientReference = Annotated[str, StringConstraints(pattern=r"^DEMO-[0-9]{4}$")]
LabReference = Annotated[str, StringConstraints(pattern=r"^LAB-[0-9a-f]{32}$")]


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    patient_ref: PatientReference
    test_code: Literal["CBC", "CRP"]
    priority: Literal["routine", "urgent"]


class LabAcknowledgement(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    external_reference: LabReference
    status: Literal["accepted"]


class OrderResponse(OrderRequest):
    id: UUID
    status: Literal["accepted"]
    external_reference: LabReference


class OrderList(BaseModel):
    items: list[OrderResponse]


class ErrorResponse(BaseModel):
    detail: str
