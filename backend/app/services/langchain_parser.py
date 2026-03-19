"""
LangChain Parser Service
Semantic parsing of OCR text using LLM to extract structured invoice data.
"""

import json
import re
from datetime import date
from decimal import Decimal
from typing import Any

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field, field_validator

from app.config import settings


# Pydantic models for structured output
class InvoiceData(BaseModel):
    """Structured data extracted from supplier invoice."""
    ginner_name: str | None = Field(default=None, description="Name of the cotton supplier/ginner")
    invoice_no: str | None = Field(default=None, description="Invoice number")
    invoice_date: str | None = Field(default=None, description="Invoice date in YYYY-MM-DD format")
    total_weight_kg: float | None = Field(default=None, description="Total weight in kilograms")
    candy_rate: float | None = Field(default=None, description="Rate per Candy (356 kg) in INR")
    bale_numbers: list[str] = Field(default_factory=list, description="List of bale numbers")
    bale_count: int | None = Field(default=None, description="Total number of bales")
    micronaire_value: float | None = Field(default=None, description="Micronaire (Mic) value")
    staple_length: float | None = Field(default=None, description="Staple length in mm")
    moisture_percent: float | None = Field(default=None, description="Moisture percentage")
    trash_percent: float | None = Field(default=None, description="Trash percentage")
    
    @field_validator("invoice_date", mode="before")
    @classmethod
    def parse_date(cls, v: Any) -> str | None:
        if not v:
            return None
        if isinstance(v, date):
            return v.isoformat()
        # Try to normalize various date formats
        v = str(v).strip()
        # Common patterns: DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
        patterns = [
            (r"(\d{2})[/-](\d{2})[/-](\d{4})", lambda m: f"{m[3]}-{m[2]}-{m[1]}"),
            (r"(\d{4})[/-](\d{2})[/-](\d{2})", lambda m: f"{m[1]}-{m[2]}-{m[3]}"),
        ]
        for pattern, formatter in patterns:
            match = re.match(pattern, v)
            if match:
                return formatter(match)
        return v


class WeighbridgeData(BaseModel):
    """Structured data extracted from weighbridge slip."""
    truck_no: str | None = Field(default=None, description="Vehicle registration number")
    gross_weight_kg: float | None = Field(default=None, description="Gross weight in kg")
    tare_weight_kg: float | None = Field(default=None, description="Vehicle tare weight in kg")
    net_weight_kg: float | None = Field(default=None, description="Net weight (gross - tare) in kg")
    weighment_date: str | None = Field(default=None, description="Date of weighment in YYYY-MM-DD format")
    weighment_time: str | None = Field(default=None, description="Time of weighment")
    slip_no: str | None = Field(default=None, description="Weighbridge slip number")


# Prompt templates for textile industry documents
INVOICE_PARSING_PROMPT = """You are an expert at parsing textile industry invoices, specifically cotton procurement documents.

Extract the following information from the OCR text below. The document is a cotton supplier invoice from a ginner/supplier.

Key Textile Industry Terms to Look For:
- "Mic" or "Micronaire": Cotton fiber fineness measurement (typically 3.5-5.0)
- "Candy Rate" or "Rate/Candy": Price per 356 kg of cotton in INR
- "Bale No" or "Bale List" or "Lot No": Individual cotton bale identifiers
- "Staple" or "Staple Length": Fiber length measurement in mm
- "Gross Wt" / "Net Wt" / "Weight": Weight measurements in kg or quintals
- "Moisture" or "MR": Moisture percentage
- "Trash": Trash/impurity percentage

Note: 1 Quintal = 100 kg, 1 Candy = 356 kg

{format_instructions}

OCR Text:
---
{ocr_text}
---

Extract the structured data carefully. If a field is not found, use null.
Ensure all weights are converted to kilograms.
Ensure the candy rate is the rate per 356 kg (one Candy).
"""

WEIGHBRIDGE_PARSING_PROMPT = """You are an expert at parsing weighbridge slips from textile mills.

Extract the following information from the OCR text below. The document is a weighbridge slip recording the weight of a cotton delivery truck.

Key Terms to Look For:
- "Truck No" / "Vehicle No" / "Lorry No": Vehicle registration number
- "Gross Wt" / "Gross Weight": Total weight of loaded vehicle
- "Tare Wt" / "Tare Weight": Empty vehicle weight
- "Net Wt" / "Net Weight": Weight of goods (gross - tare)
- "Date" / "Dt": Date of weighment
- "Time": Time of weighment
- "Slip No" / "Sr No": Weighbridge receipt number

Note: All weights should be in kilograms. Convert if in quintals (1 quintal = 100 kg).

{format_instructions}

OCR Text:
---
{ocr_text}
---

Extract the structured data carefully. If a field is not found, use null.
"""


class LangChainParser:
    """Service for semantic parsing of OCR text using LangChain."""
    
    def __init__(self):
        self.llm = None
        self._initialize_llm()
    
    def _initialize_llm(self) -> None:
        """Initialize the LLM based on available API keys."""
        # Try Google Gemini first (as per implementation plan)
        if settings.google_api_key:
            from langchain_google_genai import ChatGoogleGenerativeAI
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=settings.google_api_key,
                temperature=0.1,
            )
        elif settings.openai_api_key:
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",
                api_key=settings.openai_api_key,
                temperature=0.1,
            )
        else:
            # No LLM configured - will use regex fallback
            self.llm = None
    
    def parse_invoice(self, ocr_text: str) -> InvoiceData:
        """
        Parse invoice OCR text into structured data.
        
        Args:
            ocr_text: Raw text extracted from invoice
            
        Returns:
            InvoiceData with extracted fields
        """
        if not ocr_text or not ocr_text.strip():
            return InvoiceData()
        
        # If LLM is available, use it for parsing
        if self.llm:
            return self._parse_with_llm(ocr_text, InvoiceData, INVOICE_PARSING_PROMPT)
        else:
            # Fallback to regex-based parsing
            return self._parse_invoice_regex(ocr_text)
    
    def parse_weighbridge(self, ocr_text: str) -> WeighbridgeData:
        """
        Parse weighbridge slip OCR text into structured data.
        
        Args:
            ocr_text: Raw text extracted from weighbridge slip
            
        Returns:
            WeighbridgeData with extracted fields
        """
        if not ocr_text or not ocr_text.strip():
            return WeighbridgeData()
        
        if self.llm:
            return self._parse_with_llm(ocr_text, WeighbridgeData, WEIGHBRIDGE_PARSING_PROMPT)
        else:
            return self._parse_weighbridge_regex(ocr_text)
    
    def _parse_with_llm(
        self,
        ocr_text: str,
        output_model: type[BaseModel],
        prompt_template: str,
    ) -> BaseModel:
        """Use LLM to parse OCR text into structured data."""
        parser = PydanticOutputParser(pydantic_object=output_model)
        
        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["ocr_text"],
            partial_variables={"format_instructions": parser.get_format_instructions()},
        )
        
        chain = prompt | self.llm | parser
        
        try:
            result = chain.invoke({"ocr_text": ocr_text})
            return result
        except Exception as e:
            print(f"LLM parsing failed: {e}")
            # Fallback to regex
            if output_model == InvoiceData:
                return self._parse_invoice_regex(ocr_text)
            else:
                return self._parse_weighbridge_regex(ocr_text)
    
    def _parse_invoice_regex(self, ocr_text: str) -> InvoiceData:
        """Fallback regex-based parsing for invoices."""
        data = InvoiceData()
        text = ocr_text.upper()
        
        # Extract invoice number
        inv_patterns = [
            r"INV(?:OICE)?[\s#.:]*([A-Z0-9/-]+)",
            r"BILL\s*NO[\s.:]*([A-Z0-9/-]+)",
        ]
        for pattern in inv_patterns:
            match = re.search(pattern, text)
            if match:
                data.invoice_no = match.group(1).strip()
                break
        
        # Extract weight (looking for patterns like "1234 KG" or "12.34 QTL")
        weight_patterns = [
            (r"(?:NET\s*)?(?:WT|WEIGHT)[\s.:]*(\d+\.?\d*)\s*(?:KG|KGS)", 1),
            (r"(\d+\.?\d*)\s*(?:QUINTALS?|QTL)", 100),  # Convert quintals to kg
        ]
        for pattern, multiplier in weight_patterns:
            match = re.search(pattern, text)
            if match:
                data.total_weight_kg = float(match.group(1)) * multiplier
                break
        
        # Extract candy rate
        rate_patterns = [
            r"CANDY\s*RATE[\s.:]*(?:RS\.?|₹)?\s*(\d+\.?\d*)",
            r"RATE[\s/]*CANDY[\s.:]*(?:RS\.?|₹)?\s*(\d+\.?\d*)",
        ]
        for pattern in rate_patterns:
            match = re.search(pattern, text)
            if match:
                data.candy_rate = float(match.group(1))
                break
        
        # Extract micronaire
        mic_patterns = [
            r"MIC(?:RONAIRE)?[\s.:]*(\d+\.?\d*)",
        ]
        for pattern in mic_patterns:
            match = re.search(pattern, text)
            if match:
                data.micronaire_value = float(match.group(1))
                break
        
        # Extract bale numbers (look for patterns like "BALE NO: 123, 124, 125")
        bale_match = re.search(r"BALE\s*(?:NO|NOS?|LIST)[\s.:]*(.+?)(?:\n|$)", text)
        if bale_match:
            bale_text = bale_match.group(1)
            bale_numbers = re.findall(r"([A-Z0-9-]+)", bale_text)
            data.bale_numbers = bale_numbers[:20]  # Limit to 20 bales
            data.bale_count = len(data.bale_numbers)
        
        return data
    
    def _parse_weighbridge_regex(self, ocr_text: str) -> WeighbridgeData:
        """Fallback regex-based parsing for weighbridge slips."""
        data = WeighbridgeData()
        text = ocr_text.upper()
        
        # Extract truck number
        truck_patterns = [
            r"(?:TRUCK|VEHICLE|LORRY|VEH)\s*(?:NO)?[\s.:]*([A-Z]{2}\s*\d{1,2}\s*[A-Z]{1,2}\s*\d{4})",
            r"([A-Z]{2}\d{2}[A-Z]{1,2}\d{4})",
        ]
        for pattern in truck_patterns:
            match = re.search(pattern, text)
            if match:
                data.truck_no = re.sub(r"\s+", "", match.group(1))
                break
        
        # Extract weights
        weight_fields = [
            ("gross_weight_kg", r"GROSS[\s.:]*(\d+\.?\d*)"),
            ("tare_weight_kg", r"TARE[\s.:]*(\d+\.?\d*)"),
            ("net_weight_kg", r"NET[\s.:]*(\d+\.?\d*)"),
        ]
        for field, pattern in weight_fields:
            match = re.search(pattern, text)
            if match:
                setattr(data, field, float(match.group(1)))
        
        # Calculate net if not found
        if not data.net_weight_kg and data.gross_weight_kg and data.tare_weight_kg:
            data.net_weight_kg = data.gross_weight_kg - data.tare_weight_kg
        
        return data


# Singleton instance
langchain_parser = LangChainParser()
