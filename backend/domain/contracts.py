from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Code = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9-]{3,22}$")]
SampleCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{3,40}$")]
Column = Annotated[int, Field(ge=1, le=12)]
Offset = Annotated[int, Field(ge=-40, le=40)]
Label = Annotated[str, StringConstraints(pattern=r"^(clean|skew|ink_crossing)$")]


class ScanEntry(BaseModel):
    code: Code
    edition: Code


class Projection(BaseModel):
    column_no: Column
    edge_count: Annotated[int, Field(ge=0, le=100)]
    interruption_pct: Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
    top_shift: Offset
    bottom_shift: Offset


class ColumnWitness(BaseModel):
    column_no: Column
    restamped_pixel: Annotated[int, Field(ge=100, le=4000)] | None = None
    ink_preserved: bool


class SampleCorrection(BaseModel):
    code: SampleCode
    label: Label


class SampleCorrections(BaseModel):
    corrections: list[SampleCorrection]
