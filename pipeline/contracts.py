"""Pydantic v2 data contracts for trade & logistics records."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

_HS6_RE = re.compile(r"^\d{6}$")
_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class TradeRecord(BaseModel):
    """Canonical Silver-layer trade record."""

    year_month: str = Field(..., description="YYYY-MM period")
    corridor: str = Field(..., min_length=2, max_length=64)
    modal: Literal["maritime", "fluvial", "road", "rail", "air"]
    hs6: str = Field(..., description="6-digit Harmonized System code")
    partner_iso2: str = Field(..., min_length=2, max_length=2)
    net_kg: Decimal = Field(..., gt=Decimal("0"))
    fob_usd: Decimal = Field(..., ge=Decimal("0"))

    @field_validator("year_month")
    @classmethod
    def _validate_month(cls, v: str) -> str:
        val = v.strip()
        if not _MONTH_RE.match(val):
            raise ValueError("year_month must match YYYY-MM")
        return val

    @field_validator("corridor")
    @classmethod
    def _normalize_corridor(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("modal", mode="before")
    @classmethod
    def _normalize_modal(cls, v: object) -> str:
        return str(v).strip().lower()

    @field_validator("hs6")
    @classmethod
    def _validate_hs6(cls, v: str) -> str:
        val = v.strip()
        if not _HS6_RE.match(val):
            raise ValueError("hs6 must be exactly 6 numeric digits")
        return val

    @field_validator("partner_iso2")
    @classmethod
    def _normalize_iso2(cls, v: str) -> str:
        val = v.strip().upper()
        if not val.isalpha() or len(val) != 2:
            raise ValueError("partner_iso2 must be a 2-letter ISO code")
        return val

    def composite_key(self) -> tuple[str, str, str, str, str]:
        """Deterministic composite key for deduplication."""
        return (self.year_month, self.corridor, self.modal, self.hs6, self.partner_iso2)
