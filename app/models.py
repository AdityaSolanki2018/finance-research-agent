from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class ResearchDepth(str, Enum):
    QUICK = "quick"
    DETAILED = "detailed"
    COMPREHENSIVE = "comprehensive"

class ResearchRequest(BaseModel):
    company: str = Field(..., description="Company name or stock ticker. E.g. 'NVIDIA' or 'NVDA'")
    question: str = Field(..., description="The investment question you want answered")
    depth: ResearchDepth = Field(default=ResearchDepth.DETAILED, description="How deep should the research go")
    include_competitors: bool = Field(default=True, description="Whether to analyze competitor stocks")

class StockData(BaseModel):
    ticker: str
    company_name: str
    current_price: Optional[float]
    price_change_percent: Optional[float]
    market_cap: Optional[str]
    pe_ratio: Optional[float]
    fifty_two_week_high: Optional[float]
    fifty_two_week_low: Optional[float]
    analyst_recommendation: Optional[str]

class ResearchReport(BaseModel):
    company: str
    question: str
    executive_summary: str
    stock_data: Optional[StockData]
    key_findings: list[str]
    risks: list[str]
    opportunities: list[str]
    final_recommendation: str
    disclaimer: str = "This is AI-generated research only. Not financial advice. Always consult a licensed financial advisor before investing."