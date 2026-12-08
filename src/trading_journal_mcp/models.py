from typing import Literal
from pydantic import BaseModel, Field


class CreateTradeInput(BaseModel):
    """Dane wejściowe do utworzenia nowego tradu w Notion."""

    title: str = Field(..., description="Numer lub krótki tytuł tradu (kolumna #)")
    asset: str = Field(..., description="Instrument, np. SOLUSDT, LINKUSDT")
    position: Literal["Long", "Short"]
    session: Literal["NY", "Europa", "Asia"] | None = None
    r_factor: float | None = Field(default=None, description="Wynik w R, np. 2.5 lub -1.0")
    confidence: int | None = Field(default=None, ge=1, le=5, description="Pewność siebie 1-5")
    notes: str = Field(default="", description="Opis setupu, emocji i błędów")