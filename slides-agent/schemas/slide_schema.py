"""
Esquema tipado de la presentación.

Este es el "contrato" entre Claude (generador de contenido) y el renderer
(código que llama a la API de Google Slides). Claude no decide el layout
ni el formato libremente: su salida se valida contra este esquema y, si
no cumple, se rechaza y se le pide corregir (ver generator/content_generator.py).
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

Layout = Literal[
    "HERO",
    "TWO_COLUMN",
    "METRICS",
    "TIMELINE",
    "COMPARISON",
    "QUOTE",
    "TAKEAWAYS",
]

MAX_WORDS_PER_SLIDE = 28
MAX_BULLETS = 4
MAX_KPIS = 4
MAX_MILESTONES = 6
MAX_COMPARISON_ROWS = 4


class ChartSpec(BaseModel):
    type: Literal["bar", "line"]
    labels: list[str]
    values: list[float]

    @model_validator(mode="after")
    def matching_lengths(self) -> "ChartSpec":
        if len(self.labels) != len(self.values):
            raise ValueError("labels y values deben tener el mismo largo")
        return self


class Slide(BaseModel):
    layout: Layout
    title: str
    subtitle: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)
    kpis: list[str] = Field(default_factory=list)
    milestones: list[str] = Field(default_factory=list)
    comparison_left: list[str] = Field(default_factory=list)
    comparison_right: list[str] = Field(default_factory=list)
    quote: Optional[str] = None
    chart: Optional[ChartSpec] = None
    speaker_notes: Optional[str] = None

    @field_validator("bullets")
    @classmethod
    def limit_bullets(cls, v: list[str]) -> list[str]:
        if len(v) > MAX_BULLETS:
            raise ValueError(f"Máximo {MAX_BULLETS} bullets, llegaron {len(v)}")
        return v

    @field_validator("kpis")
    @classmethod
    def limit_kpis(cls, v: list[str]) -> list[str]:
        if len(v) > MAX_KPIS:
            raise ValueError(f"Máximo {MAX_KPIS} kpis, llegaron {len(v)}")
        return v

    @field_validator("milestones")
    @classmethod
    def limit_milestones(cls, v: list[str]) -> list[str]:
        if len(v) > MAX_MILESTONES:
            raise ValueError(f"Máximo {MAX_MILESTONES} milestones, llegaron {len(v)}")
        return v

    @model_validator(mode="after")
    def comparison_rows(self) -> "Slide":
        if len(self.comparison_left) > MAX_COMPARISON_ROWS or len(self.comparison_right) > MAX_COMPARISON_ROWS:
            raise ValueError(f"Máximo {MAX_COMPARISON_ROWS} filas por columna en COMPARISON")
        return self

    @model_validator(mode="after")
    def word_budget(self) -> "Slide":
        text = " ".join(
            [self.subtitle or ""]
            + self.bullets
            + self.kpis
            + self.milestones
            + self.comparison_left
            + self.comparison_right
            + [self.quote or ""]
        )
        words = len(text.split())
        if words > MAX_WORDS_PER_SLIDE:
            raise ValueError(
                f"'{self.title}' tiene {words} palabras visibles "
                f"(máximo {MAX_WORDS_PER_SLIDE})"
            )
        return self

    @model_validator(mode="after")
    def layout_matches_content(self) -> "Slide":
        required = {
            "HERO": [],
            "TWO_COLUMN": ["bullets"],
            "METRICS": ["kpis"],
            "TIMELINE": ["milestones"],
            "COMPARISON": ["comparison_left", "comparison_right"],
            "QUOTE": ["quote"],
            "TAKEAWAYS": ["bullets"],
        }
        for field in required.get(self.layout, []):
            value = getattr(self, field)
            if not value:
                raise ValueError(f"El layout {self.layout} requiere el campo '{field}'")
        return self


class Presentation(BaseModel):
    title: str
    theme: str = "minimal_light"
    slides: list[Slide]

    @model_validator(mode="after")
    def structure_rules(self) -> "Presentation":
        if not self.slides:
            raise ValueError("La presentación necesita al menos una diapositiva")
        layouts = [s.layout for s in self.slides]
        if layouts[0] != "HERO":
            raise ValueError("La primera diapositiva debe ser HERO")
        if layouts.count("HERO") != 1:
            raise ValueError("El layout HERO debe usarse exactamente una vez")
        if layouts[-1] != "TAKEAWAYS":
            raise ValueError("La última diapositiva debe ser TAKEAWAYS")
        return self
