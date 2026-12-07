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