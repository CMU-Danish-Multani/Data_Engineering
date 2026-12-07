from typing import Literal
from pydantic import BaseModel, Field, field_validator

Ticker = Literal['MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA']


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1500)
    ticker: Ticker | None = None
    fiscal_year: int | None = Field(default=None, ge=1900, le=2100)
    fiscal_quarter: int | None = Field(default=None, ge=1, le=4)
    latest: bool = True
    top_k: int = Field(default=6, ge=1, le=8)

    @field_validator('question')
    @classmethod
    def not_blank(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError('Enter a question with at least three characters.')
        return value


class Passage(BaseModel):
    id: str
    text: str
    ticker: str
    fiscal_year: int
    fiscal_quarter: int
    source_id: str
    source_url: str
    filed: str
    period_end: str
    score: float


class Evidence(BaseModel):
    id: str
    ticker: str
    fiscal_year: int
    fiscal_quarter: int
    financials: dict
    products: list[dict]


class Answer(BaseModel):
    answer: str
    sources: list[Passage]
    kpis: list[Evidence]
    status: Literal['answered', 'insufficient_evidence']


class GeneratedAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=12000)
    citations: list[str]
    insufficient_evidence: bool
