from pydantic import BaseModel,Field
from typing import Literal

ExtractionMethod = Literal["native","ocr"]
ExtractionStatus = Literal["success","failed"]

class PageExtractionResult(BaseModel):
    page_number:int = Field(strict=True,ge=1)
    text:str = Field(default="")
    character_count:int = Field(default=0,ge=0,strict=True)
    extraction_method:ExtractionMethod | None = None
    status:ExtractionStatus
    error:str | None = None



DocumentExtractionStatus = Literal["success","partial_success","failed"]

class DocumentExtractionResult(BaseModel):
    file_path:str
    status:DocumentExtractionStatus
    total_pages:int = Field(default=0,ge=0,strict=True)
    successful_pages:int = Field(default=0,ge=0,strict=True)
    failed_pages:int = Field(default=0,ge=0,strict=True)
    pages:list[PageExtractionResult] = Field(default_factory=list)
    error: str | None = None


class DocumentEligibilityResult(BaseModel):
    eligible:bool = Field(strict=True)
    reasons:list[str] = Field(default_factory=list)


class TextQualityMetrics(BaseModel):
    character_count:int = Field(ge=0)
    alphanumeric_ratio:float = Field(ge=0,le=1)
    replacement_character_ratio:float = Field(ge=0,le=1)
    printable_character_ratio:float = Field(ge=0,le=1)


class TextQualityPolicy(BaseModel):
    min_character_count: int = Field(
        default=50, ge=0, strict=True
    )
    min_alphanumeric_ratio: float = Field(
        default=0.70, ge=0, le=1
    )
    max_replacement_character_ratio: float = Field(
        default=0.01, ge=0, le=1
    )
    min_printable_character_ratio: float = Field(
        default=0.95, ge=0, le=1
    )

class TextQualityAssessment(BaseModel):
    acceptable: bool = Field(strict=True)
    metrics: TextQualityMetrics
    reasons: list[str] = Field(default_factory=list)

class PageExtractionResult(BaseModel):

    page_number: int = Field(strict=True, ge=1)
    text: str = Field(default="")
    character_count: int = Field(
        default=0, ge=0, strict=True
    )
    extraction_method: ExtractionMethod | None = None
    status: ExtractionStatus
    error: str | None = None
    quality_assessment: TextQualityAssessment | None = None


class DocumentExtractionResult(BaseModel):

    file_path: str
    status: DocumentExtractionStatus
    total_pages: int = Field(
        default=0, ge=0, strict=True
    )
    successful_pages: int = Field(
        default=0, ge=0, strict=True
    )
    failed_pages: int = Field(
        default=0, ge=0, strict=True
    )
    pages: list[PageExtractionResult] = Field(
        default_factory=list
    )
    error: str | None = None


class DocumentEligibilityResult(BaseModel):

    eligible: bool = Field(strict=True)
    reasons: list[str] = Field(default_factory=list)
