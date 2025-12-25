"""Data models for the JWST Manga Generator."""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class AgeGroup(Enum):
    ELEMENTARY = "elementary"  # 6-10
    MIDDLE_SCHOOL = "middle_school"  # 11-13
    HIGH_SCHOOL = "high_school"  # 14-17
    ADULT = "adult"  # 18+


class PanelType(Enum):
    ESTABLISHING = "establishing"  # Wide shot, setting the scene
    ACTION = "action"  # Dynamic movement
    DIALOGUE = "dialogue"  # Character conversation
    REVELATION = "revelation"  # Big discovery moment
    EXPLANATION = "explanation"  # Educational content
    CLOSEUP = "closeup"  # Emotional or detail focus


@dataclass
class JWSTArticle:
    """Represents a fetched JWST article."""

    title: str
    summary: str
    full_text: str
    source_url: str
    publication_date: str
    image_urls: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    scientific_claims: list[str] = field(default_factory=list)


@dataclass
class FactCheckResult:
    """Result of fact-checking a claim."""

    claim: str
    verified: bool
    confidence: float
    source_reference: str
    explanation: str


@dataclass
class Character:
    """A character in the manga story."""

    name: str
    role: str  # e.g., "scientist", "student", "AI guide"
    appearance: str
    personality: str
    speech_style: str


@dataclass
class ComicPanel:
    """A single panel in the manga comic."""

    panel_number: int
    panel_type: PanelType
    scene_description: str
    background_description: str
    characters_present: list[str]
    dialogue: list[
        dict
    ]  # [{"character": "name", "text": "...", "bubble_type": "speech|thought|narration"}]
    sound_effects: list[str]
    educational_content: str
    visual_focus: str
    camera_angle: (
        str  # "wide", "medium", "close", "extreme_close", "bird_eye", "worm_eye"
    )
    mood: str


@dataclass
class ComicPage:
    """A page containing multiple panels."""

    page_number: int
    panels: list[ComicPanel]
    layout_type: str  # "standard_grid", "dynamic", "splash", "split"


@dataclass
class MangaComic:
    """Complete manga comic structure."""

    title: str
    subtitle: str
    source_article: JWSTArticle
    fact_check_results: list[FactCheckResult]
    target_age_group: AgeGroup
    characters: list[Character]
    pages: list[ComicPage]
    learning_objectives: list[str]
    glossary: dict[str, str]
    credits: str
