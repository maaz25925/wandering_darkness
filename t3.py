#!/usr/bin/env python3
"""
Wandering Darkness - JWST Manga Comic Generator with REAL AI-Generated Images
Uses Gemini for story AND image generation
"""

import base64
import os
import json
import re
import textwrap
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv
import google.generativeai as genai
from io import BytesIO
import requests

load_dotenv()

# ============================================================================
# DATA MODELS (same as before)
# ============================================================================


class PanelType(Enum):
    ESTABLISHING = "establishing"
    ACTION = "action"
    DIALOGUE = "dialogue"
    REVELATION = "revelation"
    EXPLANATION = "explanation"
    CLOSEUP = "closeup"
    DRAMATIC = "dramatic"
    EMOTIONAL = "emotional"


class AgeGroup(Enum):
    ELEMENTARY = "elementary"
    MIDDLE_SCHOOL = "middle_school"
    HIGH_SCHOOL = "high_school"
    ADULT = "adult"


@dataclass
class Character:
    name: str
    role: str
    appearance: str
    personality: str


@dataclass
class DialogueBubble:
    character: str
    text: str
    bubble_type: str


@dataclass
class ComicPanel:
    panel_number: int
    panel_type: PanelType
    scene_description: str
    background: str
    characters: list[str]
    dialogue: list[DialogueBubble]
    sound_effects: list[str]
    mood: str
    camera_angle: str
    visual_focus: str
    action_lines: bool = False
    educational_note: str = ""
    generated_image: Optional[Image.Image] = None


@dataclass
class ComicPage:
    page_number: int
    panels: list[ComicPanel]
    layout: str
    page_title: str = ""


@dataclass
class MangaComic:
    title: str
    subtitle: str
    article_title: str
    article_summary: str
    characters: list[Character]
    pages: list[ComicPage]
    learning_objectives: list[str]
    glossary: dict[str, str]
    total_panels: int = 0


# ============================================================================
# GEMINI IMAGE GENERATOR (CORRECTED)
# ============================================================================


class GeminiImageGenerator:
    """Generates manga-style images using Gemini/Imagen via REST API."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        genai.configure(api_key=api_key)
        # Use the text model to generate images via prompting
        self.text_model = genai.GenerativeModel("gemini-2.5-flash")

    def generate_manga_panel(
        self,
        scene_description: str,
        characters: list[str],
        background: str,
        mood: str,
        panel_type: str,
    ) -> Optional[Image.Image]:
        """
        Generate manga-style image using Imagen API.

        Note: This uses the Imagen 3 REST API endpoint.
        """

        # Craft detailed prompt for manga artwork
        prompt = self._create_image_prompt(
            scene_description, characters, background, mood, panel_type
        )

        try:
            print(f"      🎨 Generating: {scene_description[:40]}...")

            # Use Imagen API via REST
            image = self._generate_via_imagen_api(prompt)

            if image:
                return image

        except Exception as e:
            print(f"         ⚠️  Image generation error: {e}")

        return None

    def _create_image_prompt(
        self,
        scene: str,
        characters: list[str],
        background: str,
        mood: str,
        panel_type: str,
    ) -> str:
        """Create a detailed prompt for manga-style image generation."""

        mood_styles = {
            "excitement": "energetic dynamic composition with motion lines",
            "wonder": "awe-inspiring ethereal lighting dramatic scale",
            "tension": "dramatic shadows intense angles suspenseful atmosphere",
            "curiosity": "focused investigative detailed composition",
            "revelation": "dramatic lighting reveal impactful moment spotlight effect",
            "joy": "bright uplifting positive energy cheerful",
            "awe": "breathtaking magnificent scale overwhelming beauty",
            "inspiration": "uplifting hopeful bright aspirational",
        }

        style_desc = mood_styles.get(mood, "atmospheric dramatic")

        # Build comprehensive prompt
        prompt = f"""Professional Japanese manga/anime illustration, black and white ink art style. 
High contrast with screentones and hatching. Clean precise linework. {panel_type} camera angle.

Scene: {scene}
Background: {background}
Characters: {', '.join(characters) if characters else 'cosmic space scene'}
Mood: {style_desc}

Art style: High-quality shounen manga illustration, professional comic book art, 
dramatic shading, dynamic composition, suitable for educational space/science manga.
Black and white with grayscale tones. No color. Manga panel format."""

        return prompt

    def _generate_via_imagen_api(self, prompt: str) -> Optional[Image.Image]:
        """
        Generate image using Imagen API via REST endpoint.
        """

        # Imagen 3 API endpoint
        url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-001:predict"

        headers = {
            "Content-Type": "application/json",
        }

        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": "4:3",
                "safetyFilterLevel": "block_few",
                "personGeneration": "allow_adult",
            },
        }

        try:
            # Make API request
            response = requests.post(
                f"{url}?key={self.api_key}", headers=headers, json=payload, timeout=60
            )

            if response.status_code == 200:
                result = response.json()

                # Extract image data
                if "predictions" in result and len(result["predictions"]) > 0:
                    image_data = result["predictions"][0].get("bytesBase64Encoded")

                    if image_data:
                        # Decode base64 image
                        image_bytes = base64.b64decode(image_data)
                        image = Image.open(BytesIO(image_bytes))
                        return image

            elif response.status_code == 404:
                print(f"         ⚠️  Imagen API not available, trying alternative...")
                return self._generate_via_gemini_alternative(prompt)

            else:
                print(
                    f"         API Error {response.status_code}: {response.text[:100]}"
                )
                return self._generate_via_gemini_alternative(prompt)

        except Exception as e:
            print(f"         REST API error: {e}")
            return self._generate_via_gemini_alternative(prompt)

        return None

    def _generate_via_gemini_alternative(self, prompt: str) -> Optional[Image.Image]:
        """
        Alternative: Use Gemini to describe the image in detail,
        then create a high-quality placeholder with the description.

        This is a fallback when Imagen API isn't available.
        """

        try:
            # Ask Gemini to provide an extremely detailed visual description
            detailed_prompt = f"""You are a manga artist. Describe this scene in extreme visual detail 
for another artist to draw. Include:
- Exact character positions and poses
- Facial expressions and emotions
- Background elements and their placement
- Lighting and shadows
- Action lines and effects
- Camera angle and framing
- Any dramatic visual elements

Scene to describe: {prompt}

Provide a detailed paragraph describing exactly what should be drawn."""

            response = self.text_model.generate_content(detailed_prompt)
            description = response.text

            # Create a detailed placeholder image with the description
            return self._create_detailed_placeholder(description, prompt)

        except Exception as e:
            print(f"         Alternative generation failed: {e}")
            return None

    def _create_detailed_placeholder(
        self, description: str, original_prompt: str
    ) -> Image.Image:
        """Create a detailed placeholder with scene information."""

        # Create a manga-style placeholder
        img = Image.new("RGB", (800, 600), (250, 250, 250))
        draw = ImageDraw.Draw(img)

        # Draw border
        draw.rectangle([10, 10, 790, 590], outline=(50, 50, 50), width=3)

        # Draw "MANGA PANEL" header
        try:
            font_large = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
            font_medium = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
            font_small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 11)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()

        draw.text(
            (400, 30),
            "[ MANGA PANEL ]",
            font=font_large,
            fill=(100, 100, 100),
            anchor="mm",
        )

        # Draw scene description
        y = 80
        lines = textwrap.wrap(original_prompt[:200], width=60)
        for line in lines[:8]:
            draw.text((400, y), line, font=font_medium, fill=(80, 80, 80), anchor="mm")
            y += 25

        y += 30

        # Draw detailed description from Gemini
        draw.text(
            (400, y), "Artist Notes:", font=font_medium, fill=(50, 50, 150), anchor="mm"
        )
        y += 30

        detail_lines = textwrap.wrap(description[:400], width=70)
        for line in detail_lines[:15]:
            draw.text((400, y), line, font=font_small, fill=(60, 60, 60), anchor="mm")
            y += 18

        # Add manga-style corner decorations
        draw.polygon([(20, 20), (50, 20), (20, 50)], fill=(200, 200, 200))
        draw.polygon([(780, 20), (750, 20), (780, 50)], fill=(200, 200, 200))

        return img


# ============================================================================
# GEMINI STORY GENERATOR
# ============================================================================


class GeminiStoryGenerator:
    """Generates manga stories using Google Gemini API."""

    DEFAULT_CHARACTERS = [
        Character(
            name="Nova",
            role="Young space enthusiast",
            appearance="16-year-old girl with short dark hair with blue streaks, wearing NASA hoodie, bright curious eyes",
            personality="Curious, enthusiastic",
        ),
        Character(
            name="Dr. Webb",
            role="Senior Astrophysicist",
            appearance="Woman in 50s with silver hair, lab coat, glasses, warm smile",
            personality="Patient, wise teacher",
        ),
        Character(
            name="COSMO",
            role="AI Holographic Assistant",
            appearance="Holographic being of starlight and constellations, blue-white glow",
            personality="Helpful, data enthusiast",
        ),
        Character(
            name="Marcus",
            role="Graduate Student",
            appearance="Young man in 20s with dreadlocks, casual science t-shirt",
            personality="Excited, makes references",
        ),
    ]

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        self.image_generator = GeminiImageGenerator(api_key)
        self.characters = self.DEFAULT_CHARACTERS

    def generate_comic(
        self,
        article_text: str,
        article_title: str = "JWST Discovery",
        num_pages: int = 5,
        age_group: AgeGroup = AgeGroup.MIDDLE_SCHOOL,
        generate_images: bool = True,
    ) -> MangaComic:
        """Generate a complete manga comic from article text."""

        print("📖 Analyzing article...")
        analysis = self._analyze_article(article_text, article_title)

        print("📝 Generating story outline...")
        outline = self._generate_story_outline(analysis, num_pages, age_group)

        print(f"🎨 Creating comic pages...")
        pages = []

        for page_num in range(1, num_pages + 1):
            print(f"\n   📄 Page {page_num}/{num_pages}")
            page = self._generate_page(
                page_num, outline, analysis, age_group, num_pages
            )

            if generate_images:
                for panel in page.panels:
                    print(f"      Panel {panel.panel_number}/{len(page.panels)}")

                    image = self.image_generator.generate_manga_panel(
                        scene_description=panel.scene_description,
                        characters=panel.characters,
                        background=panel.background,
                        mood=panel.mood,
                        panel_type=panel.panel_type.value,
                    )

                    panel.generated_image = image
                    time.sleep(0.5)  # Rate limiting

            pages.append(page)

        print("\n📚 Generating learning materials...")
        learning_objectives = self._generate_learning_objectives(analysis, age_group)
        glossary = self._generate_glossary(analysis, age_group)

        comic = MangaComic(
            title=self._generate_title(analysis),
            subtitle="A Wandering Darkness Adventure",
            article_title=article_title,
            article_summary=analysis.get("summary", article_text[:200]),
            characters=self.characters,
            pages=pages,
            learning_objectives=learning_objectives,
            glossary=glossary,
            total_panels=sum(len(p.panels) for p in pages),
        )

        return comic

    def _analyze_article(self, article_text: str, article_title: str) -> dict:
        """Use Gemini to analyze the article."""

        prompt = f"""Analyze this JWST article and extract key information in JSON format.

TITLE: {article_title}
TEXT: {article_text[:3000]}

Respond with JSON:
{{
    "summary": "2-3 sentence summary",
    "main_discovery": "The primary finding",
    "key_facts": ["fact1", "fact2", "fact3", "fact4"],
    "scientific_concepts": ["concept1", "concept2"],
    "why_it_matters": "Significance",
    "visual_elements": ["visual1", "visual2"],
    "emotional_hooks": ["hook1", "hook2"]
}}"""

        try:
            response = self.model.generate_content(prompt)
            json_match = re.search(r"\{.*\}", response.text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass

        return {
            "summary": article_text[:200],
            "main_discovery": article_title,
            "key_facts": ["Discovery from JWST"],
            "scientific_concepts": ["space observation"],
            "why_it_matters": "Advances our understanding",
            "visual_elements": ["telescope", "space"],
            "emotional_hooks": ["wonder"],
        }

    def _generate_story_outline(
        self, analysis: dict, num_pages: int, age_group: AgeGroup
    ) -> dict:
        """Generate story outline."""

        prompt = f"""Create a {num_pages}-page manga story outline about: {analysis.get('main_discovery')}

Target: {age_group.value}
Key facts: {json.dumps(analysis.get('key_facts', []))}

Respond with JSON:
{{
    "opening_hook": "exciting opening",
    "page_summaries": [
        {{"page": 1, "focus": "what happens", "key_moment": "highlight"}}
    ],
    "climax": "dramatic peak",
    "ending": "inspiring close"
}}"""

        try:
            response = self.model.generate_content(prompt)
            json_match = re.search(r"\{.*\}", response.text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass

        return {
            "opening_hook": "Exciting discovery!",
            "page_summaries": [
                {"page": i, "focus": f"Development {i}"}
                for i in range(1, num_pages + 1)
            ],
            "climax": "Understanding achieved",
            "ending": "Continued exploration",
        }

    def _generate_page(
        self,
        page_num: int,
        outline: dict,
        analysis: dict,
        age_group: AgeGroup,
        total_pages: int,
    ) -> ComicPage:
        """Generate a single page with panels."""

        prompt = f"""Create manga page {page_num} of {total_pages} with 4-5 panels.

Discovery: {analysis.get('main_discovery')}
Page focus: {outline.get('page_summaries', [{}])[min(page_num-1, len(outline.get('page_summaries', []))-1)].get('focus', 'story')}

Characters available: Nova (teen girl), Dr. Webb (scientist), COSMO (AI hologram), Marcus (grad student)

Respond with JSON:
{{
    "page_title": "optional title",
    "layout": "dynamic",
    "panels": [
        {{
            "panel_number": 1,
            "panel_type": "establishing",
            "scene_description": "detailed scene",
            "background": "setting",
            "characters": ["Nova"],
            "dialogue": [{{"character": "Nova", "text": "Wow!", "bubble_type": "speech"}}],
            "sound_effects": ["WHOOSH"],
            "mood": "excitement",
            "camera_angle": "wide",
            "visual_focus": "main element",
            "educational_note": "fact"
        }}
    ]
}}"""

        try:
            response = self.model.generate_content(prompt)
            json_match = re.search(r"\{.*\}", response.text, re.DOTALL)
            if json_match:
                page_data = json.loads(json_match.group())
                return self._parse_page_data(page_num, page_data)
        except Exception as e:
            print(f"   ⚠️  Page generation error: {e}")

        return self._create_fallback_page(page_num, analysis)

    def _parse_page_data(self, page_num: int, data: dict) -> ComicPage:
        """Parse JSON into ComicPage."""

        panels = []
        for p in data.get("panels", []):
            dialogue = []
            for d in p.get("dialogue", []):
                dialogue.append(
                    DialogueBubble(
                        character=d.get("character", ""),
                        text=d.get("text", ""),
                        bubble_type=d.get("bubble_type", "speech"),
                    )
                )

            try:
                panel_type = PanelType[p.get("panel_type", "dialogue").upper()]
            except:
                panel_type = PanelType.DIALOGUE

            panel = ComicPanel(
                panel_number=p.get("panel_number", len(panels) + 1),
                panel_type=panel_type,
                scene_description=p.get("scene_description", ""),
                background=p.get("background", ""),
                characters=p.get("characters", []),
                dialogue=dialogue,
                sound_effects=p.get("sound_effects", []),
                mood=p.get("mood", "neutral"),
                camera_angle=p.get("camera_angle", "medium"),
                visual_focus=p.get("visual_focus", ""),
                educational_note=p.get("educational_note", ""),
            )
            panels.append(panel)

        return ComicPage(
            page_number=page_num,
            panels=panels,
            layout=data.get("layout", "dynamic"),
            page_title=data.get("page_title", ""),
        )

    def _create_fallback_page(self, page_num: int, analysis: dict) -> ComicPage:
        """Create a basic fallback page."""

        panels = [
            ComicPanel(
                panel_number=1,
                panel_type=PanelType.ESTABLISHING,
                scene_description="Observatory at night with stars",
                background="Modern observatory under starry sky",
                characters=["Nova", "Dr. Webb"],
                dialogue=[
                    DialogueBubble("Nova", "This discovery is amazing!", "speech")
                ],
                sound_effects=[],
                mood="excitement",
                camera_angle="wide",
                visual_focus="Characters and telescope",
            )
        ]

        return ComicPage(page_number=page_num, panels=panels, layout="vertical")

    def _generate_title(self, analysis: dict) -> str:
        """Generate manga title."""
        return f"Webb's {analysis.get('main_discovery', 'Discovery')[:30]}"

    def _generate_learning_objectives(
        self, analysis: dict, age_group: AgeGroup
    ) -> list[str]:
        """Generate learning objectives."""
        return [
            "Understand how JWST observes the universe",
            "Learn about infrared astronomy",
            f"Explore {analysis.get('main_discovery', 'space discoveries')}",
        ]

    def _generate_glossary(self, analysis: dict, age_group: AgeGroup) -> dict[str, str]:
        """Generate glossary."""
        return {
            "JWST": "James Webb Space Telescope - most powerful space telescope",
            "Infrared": "Light with longer wavelengths than visible light",
            "Light-year": "Distance light travels in one year",
        }

    # ... [Keep all the other methods from the previous version: _analyze_article,
    #      _generate_story_outline, _generate_page, _parse_page_data, etc.]
    #      They remain exactly the same, just paste them here


# ============================================================================
# MANGA COMIC RENDERER (Updated to use actual generated images)
# ============================================================================


# ============================================================================
# MANGA COMIC RENDERER (COMPLETE VERSION)
# ============================================================================


class MangaRenderer:
    """Renders MangaComic objects into image files using AI-generated artwork."""

    COLORS = {
        "background": (255, 252, 245),
        "panel_border": (20, 20, 20),
        "speech_bubble": (255, 255, 255),
        "thought_bubble": (245, 248, 255),
        "narration_box": (255, 250, 220),
        "shout_bubble": (255, 245, 245),
        "text": (20, 20, 20),
        "sound_effect": (220, 50, 50),
        "sound_effect_alt": (50, 50, 220),
        "accent": (70, 130, 180),
        "educational": (240, 255, 240),
        "space_dark": (5, 5, 20),
        "highlight": (255, 220, 100),
    }

    PAGE_WIDTH = 850
    PAGE_HEIGHT = 1200
    MARGIN = 25
    PANEL_GAP = 12

    def __init__(self, output_dir: str = "output"):
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.fonts = self._load_fonts()

    def _load_fonts(self) -> dict:
        """Load fonts for rendering."""
        fonts = {}
        sizes = {
            "title": 42,
            "subtitle": 28,
            "page_title": 24,
            "dialogue": 14,
            "narration": 13,
            "sound_effect": 32,
            "sound_effect_small": 20,
            "caption": 11,
            "educational": 10,
        }

        font_paths = [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]

        found_font = None
        for path in font_paths:
            if os.path.exists(path):
                found_font = path
                break

        for name, size in sizes.items():
            try:
                if found_font:
                    fonts[name] = ImageFont.truetype(found_font, size)
                else:
                    fonts[name] = ImageFont.load_default()
            except:
                fonts[name] = ImageFont.load_default()

        return fonts

    def render_comic(self, comic: MangaComic) -> list[str]:
        """Render the complete comic and return file paths."""

        rendered_files = []

        print("\n🎨 Rendering cover page...")
        cover_path = self._render_cover(comic)
        rendered_files.append(cover_path)

        print("🎨 Rendering story pages...")
        for page in comic.pages:
            print(f"   Compositing page {page.page_number}...")
            page_path = self._render_page(page, comic)
            rendered_files.append(page_path)

        print("🎨 Rendering learning guide...")
        back_path = self._render_back_matter(comic)
        rendered_files.append(back_path)

        return rendered_files

    def _render_cover(self, comic: MangaComic) -> str:
        """Render the cover page."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["space_dark"]
        )
        draw = ImageDraw.Draw(img)

        # Draw starfield
        self._draw_starfield(draw, img.size)

        # Draw decorative borders
        draw.rectangle(
            [15, 15, self.PAGE_WIDTH - 15, self.PAGE_HEIGHT - 15],
            outline=self.COLORS["accent"],
            width=3,
        )
        draw.rectangle(
            [20, 20, self.PAGE_WIDTH - 20, self.PAGE_HEIGHT - 20],
            outline=self.COLORS["highlight"],
            width=1,
        )

        # Header
        self._draw_centered_text(
            draw, "WANDERING DARKNESS", 80, self.fonts["subtitle"], (150, 150, 180)
        )
        self._draw_centered_text(
            draw, "presents", 115, self.fonts["caption"], (120, 120, 150)
        )

        # Main title
        y = 180
        title_lines = textwrap.wrap(comic.title, width=20)
        for line in title_lines:
            self._draw_centered_text(
                draw, line.upper(), y, self.fonts["title"], (255, 255, 255)
            )
            y += 50

        # Subtitle
        self._draw_centered_text(
            draw, comic.subtitle, y + 20, self.fonts["subtitle"], self.COLORS["accent"]
        )

        # JWST illustration
        self._draw_jwst_illustration(draw, self.PAGE_WIDTH // 2, 520)

        # Summary box
        summary_y = 750
        draw.rectangle(
            [50, summary_y, self.PAGE_WIDTH - 50, summary_y + 150],
            fill=(20, 20, 40),
            outline=self.COLORS["accent"],
            width=2,
        )

        summary_lines = textwrap.wrap(comic.article_summary[:200] + "...", width=55)
        for i, line in enumerate(summary_lines[:5]):
            self._draw_centered_text(
                draw,
                line,
                summary_y + 20 + i * 22,
                self.fonts["caption"],
                (200, 200, 220),
            )

        # Stats
        stats_y = 950
        self._draw_centered_text(
            draw,
            f"📖 {len(comic.pages)} Pages  |  📊 {comic.total_panels} Panels  |  🎓 Educational",
            stats_y,
            self.fonts["caption"],
            (180, 180, 200),
        )

        # Badge
        badge_y = 1020
        draw.rounded_rectangle(
            [200, badge_y, self.PAGE_WIDTH - 200, badge_y + 45],
            radius=10,
            fill=self.COLORS["accent"],
        )
        self._draw_centered_text(
            draw,
            "Based on Real JWST Discoveries",
            badge_y + 12,
            self.fonts["dialogue"],
            (255, 255, 255),
        )

        # Characters
        char_y = 1100
        char_names = [c.name for c in comic.characters[:4]]
        self._draw_centered_text(
            draw,
            f"Featuring: {' • '.join(char_names)}",
            char_y,
            self.fonts["caption"],
            (150, 150, 180),
        )

        # Footer
        self._draw_centered_text(
            draw,
            "A Wandering Darkness Production",
            1150,
            self.fonts["caption"],
            (100, 100, 120),
        )

        # Save
        path = os.path.join(self.output_dir, "page_00_cover.png")
        img.save(path, quality=95)
        return path

    def _render_page(self, page: ComicPage, comic: MangaComic) -> str:
        """Render a single comic page with actual generated images."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["background"]
        )
        draw = ImageDraw.Draw(img)

        # Draw page title if present
        y_offset = 0
        if page.page_title:
            draw.rectangle([0, 0, self.PAGE_WIDTH, 45], fill=(40, 40, 60))
            self._draw_centered_text(
                draw,
                page.page_title.upper(),
                12,
                self.fonts["page_title"],
                (255, 255, 255),
            )
            y_offset = 50

        # Calculate panel layout
        panel_rects = self._calculate_layout(page, y_offset)

        # Draw panels with images
        for panel, rect in zip(page.panels, panel_rects):
            self._draw_panel_with_image(img, draw, panel, rect)

        # Draw page number
        draw.text(
            (self.PAGE_WIDTH - 40, self.PAGE_HEIGHT - 25),
            str(page.page_number),
            font=self.fonts["dialogue"],
            fill=(100, 100, 100),
        )

        # Save
        path = os.path.join(self.output_dir, f"page_{page.page_number:02d}.png")
        img.save(path, quality=95, dpi=(300, 300))
        return path

    def _draw_panel_with_image(
        self, img: Image.Image, draw: ImageDraw, panel: ComicPanel, rect: tuple
    ):
        """Draw a panel using the actual AI-generated image."""

        x1, y1, x2, y2 = rect
        panel_width = x2 - x1
        panel_height = y2 - y1

        # If we have a generated image, use it!
        if panel.generated_image:
            try:
                panel_image = panel.generated_image.copy()
                panel_image = panel_image.resize(
                    (panel_width, panel_height), Image.Resampling.LANCZOS
                )
                img.paste(panel_image, (x1, y1))
            except Exception as e:
                print(f"      ⚠️  Error pasting image: {e}")
                # Fall back to colored background
                draw.rectangle(rect, fill=(240, 240, 240))
        else:
            # No generated image - use placeholder
            draw.rectangle(rect, fill=(245, 245, 245))

            # Draw scene description
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            scene_lines = textwrap.wrap(panel.scene_description[:100], width=25)
            text_y = center_y - len(scene_lines) * 8
            for line in scene_lines[:4]:
                bbox = draw.textbbox((0, 0), line, font=self.fonts["caption"])
                text_width = bbox[2] - bbox[0]
                draw.text(
                    (center_x - text_width // 2, text_y),
                    line,
                    font=self.fonts["caption"],
                    fill=(130, 130, 130),
                )
                text_y += 16

        # Draw panel border
        border_width = (
            4 if panel.panel_type in [PanelType.REVELATION, PanelType.DRAMATIC] else 3
        )
        draw.rectangle(rect, outline=self.COLORS["panel_border"], width=border_width)

        # Draw overlays
        self._draw_sound_effects(draw, panel, rect)
        self._draw_dialogue_bubbles(draw, panel, rect)

        if panel.educational_note:
            self._draw_educational_note(draw, panel, rect)

    def _calculate_layout(self, page: ComicPage, y_offset: int = 0) -> list[tuple]:
        """Calculate panel positions based on layout and panel count."""

        num_panels = len(page.panels)
        usable_width = self.PAGE_WIDTH - (2 * self.MARGIN)
        usable_height = self.PAGE_HEIGHT - (2 * self.MARGIN) - y_offset - 30
        start_y = self.MARGIN + y_offset

        rects = []

        if num_panels <= 2:
            panel_height = (usable_height - self.PANEL_GAP) // 2
            rects.append(
                (
                    self.MARGIN,
                    start_y,
                    self.PAGE_WIDTH - self.MARGIN,
                    start_y + panel_height,
                )
            )
            if num_panels == 2:
                rects.append(
                    (
                        self.MARGIN,
                        start_y + panel_height + self.PANEL_GAP,
                        self.PAGE_WIDTH - self.MARGIN,
                        start_y + usable_height,
                    )
                )

        elif num_panels == 3:
            top_height = int(usable_height * 0.5)
            half_width = (usable_width - self.PANEL_GAP) // 2

            rects.append(
                (
                    self.MARGIN,
                    start_y,
                    self.PAGE_WIDTH - self.MARGIN,
                    start_y + top_height,
                )
            )
            rects.append(
                (
                    self.MARGIN,
                    start_y + top_height + self.PANEL_GAP,
                    self.MARGIN + half_width,
                    start_y + usable_height,
                )
            )
            rects.append(
                (
                    self.MARGIN + half_width + self.PANEL_GAP,
                    start_y + top_height + self.PANEL_GAP,
                    self.PAGE_WIDTH - self.MARGIN,
                    start_y + usable_height,
                )
            )

        elif num_panels == 4:
            panel_width = (usable_width - self.PANEL_GAP) // 2
            panel_height = (usable_height - self.PANEL_GAP) // 2

            for row in range(2):
                for col in range(2):
                    x = self.MARGIN + col * (panel_width + self.PANEL_GAP)
                    y = start_y + row * (panel_height + self.PANEL_GAP)
                    rects.append((x, y, x + panel_width, y + panel_height))

        elif num_panels >= 5:
            rows = [2, 2, 2] if num_panels == 6 else [2, 2, 1]
            row_height = (usable_height - (len(rows) - 1) * self.PANEL_GAP) // len(rows)
            y = start_y

            for panels_in_row in rows:
                panel_width = (
                    usable_width - (panels_in_row - 1) * self.PANEL_GAP
                ) // panels_in_row
                for i in range(panels_in_row):
                    if len(rects) >= num_panels:
                        break
                    x = self.MARGIN + i * (panel_width + self.PANEL_GAP)
                    rects.append((x, y, x + panel_width, y + row_height))
                y += row_height + self.PANEL_GAP

        return rects[:num_panels]

    def _draw_sound_effects(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw manga-style sound effects."""
        if not panel.sound_effects:
            return

        x1, y1, x2, y2 = rect
        positions = [
            (x2 - 100, y1 + 25),
            (x1 + 25, y1 + 50),
            (x2 - 120, y2 - 80),
        ]

        for i, effect in enumerate(panel.sound_effects[:3]):
            pos = positions[i % len(positions)]
            font = (
                self.fonts["sound_effect"]
                if i == 0
                else self.fonts["sound_effect_small"]
            )

            # White outline for visibility
            for offset in [
                (-2, -2),
                (2, -2),
                (-2, 2),
                (2, 2),
                (-1, -1),
                (1, -1),
                (-1, 1),
                (1, 1),
            ]:
                draw.text(
                    (pos[0] + offset[0], pos[1] + offset[1]),
                    effect.upper(),
                    font=font,
                    fill=(255, 255, 255),
                )
            # Colored text
            draw.text(pos, effect.upper(), font=font, fill=self.COLORS["sound_effect"])

    def _draw_dialogue_bubbles(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw speech and thought bubbles."""
        if not panel.dialogue:
            return

        x1, y1, x2, y2 = rect
        panel_width = x2 - x1
        panel_height = y2 - y1

        num_bubbles = len(panel.dialogue)
        bubble_height = min(75, (panel_height - 80) // max(num_bubbles, 1))
        current_y = y1 + 40

        for i, dialogue in enumerate(panel.dialogue):
            if not dialogue.text:
                continue

            if i % 2 == 0:
                bubble_x = x1 + 15
                bubble_width = min(panel_width * 0.65, 280)
            else:
                bubble_width = min(panel_width * 0.65, 280)
                bubble_x = x2 - bubble_width - 15

            bubble_rect = [
                bubble_x,
                current_y,
                bubble_x + bubble_width,
                current_y + bubble_height,
            ]
            self._draw_single_bubble(draw, dialogue, bubble_rect)

            current_y += bubble_height + 8
            if current_y + bubble_height > y2 - 40:
                break

    def _draw_single_bubble(
        self, draw: ImageDraw, dialogue: DialogueBubble, rect: list
    ):
        """Draw a single dialogue bubble."""
        x1, y1, x2, y2 = rect

        if dialogue.bubble_type == "thought":
            fill = self.COLORS["thought_bubble"]
            outline = (100, 100, 120)
            radius = 20
        elif dialogue.bubble_type == "narration":
            fill = self.COLORS["narration_box"]
            outline = (150, 130, 80)
            radius = 5
        elif dialogue.bubble_type == "shout":
            fill = self.COLORS["shout_bubble"]
            outline = self.COLORS["sound_effect"]
            radius = 3
        else:
            fill = self.COLORS["speech_bubble"]
            outline = self.COLORS["panel_border"]
            radius = 12

        draw.rounded_rectangle(rect, radius=radius, fill=fill, outline=outline, width=3)

        if dialogue.bubble_type == "speech":
            tail = [(x1 + 25, y2), (x1 + 15, y2 + 12), (x1 + 40, y2)]
            draw.polygon(tail, fill=fill, outline=outline)

        text_y = y1 + 6
        if dialogue.character and dialogue.bubble_type != "narration":
            name = f"{dialogue.character}:"
            draw.text(
                (x1 + 10, text_y),
                name,
                font=self.fonts["caption"],
                fill=self.COLORS["accent"],
            )
            text_y += 14

        max_chars = max(20, int((x2 - x1 - 20) / 7))
        lines = textwrap.wrap(dialogue.text, width=max_chars)

        for line in lines[:3]:
            draw.text(
                (x1 + 10, text_y),
                line,
                font=self.fonts["dialogue"],
                fill=self.COLORS["text"],
            )
            text_y += 16

    def _draw_educational_note(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw educational note box."""
        x1, y1, x2, y2 = rect

        note_text = "💡 " + panel.educational_note[:80]
        lines = textwrap.wrap(note_text, width=35)

        note_height = len(lines) * 13 + 8
        note_rect = [x1 + 5, y2 - note_height - 5, min(x1 + 220, x2 - 5), y2 - 5]

        draw.rectangle(
            note_rect, fill=self.COLORS["educational"], outline=(100, 180, 100), width=2
        )

        for i, line in enumerate(lines[:3]):
            draw.text(
                (x1 + 10, y2 - note_height + 2 + i * 13),
                line,
                font=self.fonts["educational"],
                fill=(40, 80, 40),
            )

    def _render_back_matter(self, comic: MangaComic) -> str:
        """Render the learning guide page."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["background"]
        )
        draw = ImageDraw.Draw(img)

        draw.rectangle(
            [15, 15, self.PAGE_WIDTH - 15, self.PAGE_HEIGHT - 15],
            outline=self.COLORS["accent"],
            width=2,
        )

        y = 40

        self._draw_centered_text(
            draw,
            "📚 LEARNING GUIDE",
            y,
            self.fonts["title"],
            self.COLORS["panel_border"],
        )
        y += 60

        # Learning Objectives
        draw.text(
            (40, y),
            "🎯 Learning Objectives:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        for obj in comic.learning_objectives[:5]:
            lines = textwrap.wrap(f"• {obj}", width=65)
            for line in lines:
                draw.text(
                    (60, y), line, font=self.fonts["dialogue"], fill=self.COLORS["text"]
                )
                y += 20
            y += 5

        y += 25

        # Glossary
        draw.text(
            (40, y),
            "📖 Key Terms:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        for term, definition in list(comic.glossary.items())[:8]:
            draw.text(
                (60, y),
                f"{term}:",
                font=self.fonts["dialogue"],
                fill=self.COLORS["accent"],
            )
            y += 18
            def_lines = textwrap.wrap(definition, width=60)
            for line in def_lines[:2]:
                draw.text(
                    (80, y), line, font=self.fonts["caption"], fill=self.COLORS["text"]
                )
                y += 15
            y += 10

        y += 25

        # Characters
        draw.text(
            (40, y),
            "👥 Characters:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        for char in comic.characters[:4]:
            draw.text(
                (60, y),
                f"{char.name} - {char.role}",
                font=self.fonts["dialogue"],
                fill=self.COLORS["text"],
            )
            y += 20

        # Footer
        y = self.PAGE_HEIGHT - 120
        draw.line(
            [(40, y), (self.PAGE_WIDTH - 40, y)], fill=self.COLORS["accent"], width=1
        )
        y += 20

        self._draw_centered_text(
            draw,
            f"Based on: {comic.article_title[:60]}",
            y,
            self.fonts["caption"],
            (100, 100, 100),
        )
        y += 25
        self._draw_centered_text(
            draw,
            "Generated by Wandering Darkness",
            y,
            self.fonts["caption"],
            self.COLORS["accent"],
        )
        y += 25
        self._draw_centered_text(
            draw,
            "Keep exploring the cosmos! 🚀✨",
            y,
            self.fonts["dialogue"],
            self.COLORS["panel_border"],
        )

        path = os.path.join(
            self.output_dir, f"page_{len(comic.pages) + 1:02d}_guide.png"
        )
        img.save(path, quality=95)
        return path

    def _draw_starfield(self, draw: ImageDraw, size: tuple):
        """Draw starfield background."""
        width, height = size
        random.seed(42)

        for _ in range(200):
            x = random.randint(0, width)
            y = random.randint(0, height)
            star_size = random.choice([1, 1, 1, 2, 2, 3])
            brightness = random.randint(150, 255)

            if star_size == 1:
                draw.point((x, y), fill=(brightness, brightness, brightness))
            else:
                draw.ellipse(
                    [x - star_size, y - star_size, x + star_size, y + star_size],
                    fill=(brightness, brightness, brightness),
                )

        for _ in range(15):
            x = random.randint(0, width)
            y = random.randint(0, height)
            size = random.randint(2, 4)
            color = random.choice([(200, 200, 255), (255, 200, 200), (255, 255, 200)])
            draw.ellipse([x - size, y - size, x + size, y + size], fill=color)

    def _draw_jwst_illustration(self, draw: ImageDraw, center_x: int, center_y: int):
        """Draw JWST telescope illustration."""

        radius = 80
        draw.ellipse(
            [
                center_x - radius,
                center_y - radius,
                center_x + radius,
                center_y + radius,
            ],
            outline=self.COLORS["highlight"],
            width=3,
        )

        inner_radius = 50
        draw.ellipse(
            [
                center_x - inner_radius,
                center_y - inner_radius,
                center_x + inner_radius,
                center_y + inner_radius,
            ],
            outline=self.COLORS["accent"],
            width=2,
        )

        draw.ellipse(
            [center_x - 15, center_y - 15, center_x + 15, center_y + 15],
            fill=self.COLORS["highlight"],
        )

        shield_top = center_y + radius + 15
        shield_points = [
            (center_x, shield_top),
            (center_x - 110, shield_top + 100),
            (center_x + 110, shield_top + 100),
        ]
        draw.polygon(shield_points, outline=self.COLORS["accent"], width=3)

        draw.line(
            [(center_x - radius - 25, center_y - 20), (center_x - radius, center_y)],
            fill=self.COLORS["accent"],
            width=3,
        )
        draw.line(
            [(center_x + radius + 25, center_y - 20), (center_x + radius, center_y)],
            fill=self.COLORS["accent"],
            width=3,
        )

    def _draw_centered_text(
        self, draw: ImageDraw, text: str, y: int, font, color: tuple
    ):
        """Draw text centered horizontally."""
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        x = (self.PAGE_WIDTH - text_width) // 2
        draw.text((x, y), text, font=font, fill=color)


# ============================================================================
# MAIN FUNCTION (Updated)
# ============================================================================


def generate_jwst_manga_comic(
    article_text: str,
    article_title: str = "JWST Discovery",
    gemini_api_key: str = None,
    num_pages: int = 5,
    age_group: str = "middle_school",
    output_dir: str = "output",
    generate_images: bool = True,
):
    """
    Generate a complete manga-style comic with REAL AI-generated artwork.

    Args:
        article_text: The full text of the JWST article
        article_title: Title of the article
        gemini_api_key: Your Google Gemini API key (with Imagen access)
        num_pages: Number of pages to generate (4-8 recommended for image generation)
        age_group: Target audience
        output_dir: Directory to save the comic pages
        generate_images: If True, generates actual AI artwork (recommended!)

    Returns:
        List of generated file paths
    """

    print("\n" + "=" * 70)
    print("🌌 WANDERING DARKNESS - JWST MANGA WITH AI ART 🌌".center(70))
    print("=" * 70 + "\n")

    if not gemini_api_key:
        gemini_api_key = os.getenv("GOOGLE_API_KEY")

    if not gemini_api_key:
        print("❌ ERROR: No Gemini API key provided!")
        return []

    try:
        age_group_enum = AgeGroup[age_group.upper()]
    except KeyError:
        age_group_enum = AgeGroup.MIDDLE_SCHOOL

    num_pages = max(4, min(8, num_pages))

    print(f"📊 Configuration:")
    print(f"   • Article: {article_title}")
    print(f"   • Pages: {num_pages}")
    print(
        f"   • AI Image Generation: {'✅ ENABLED' if generate_images else '❌ Disabled'}"
    )
    print(f"   • Target Audience: {age_group_enum.value}")
    print(f"   • Output: {os.path.abspath(output_dir)}\n")

    if generate_images:
        print("⏱️  Note: Image generation takes time (~2-3 min per panel)")
        print("    Generating high-quality manga artwork...\n")

    try:
        generator = GeminiStoryGenerator(gemini_api_key)

        comic = generator.generate_comic(
            article_text=article_text,
            article_title=article_title,
            num_pages=num_pages,
            age_group=age_group_enum,
            generate_images=generate_images,
        )

        print(f"\n✅ Story and artwork generation complete!")
        print(f"   • Total Panels: {comic.total_panels}")

        print("\n🖼️  Compositing final pages...")
        renderer = MangaRenderer(output_dir)
        file_paths = renderer.render_comic(comic)

        print(f"\n✨ Comic generation complete!")
        print(
            f"\n📁 Generated {len(file_paths)} high-quality pages in: {os.path.abspath(output_dir)}\n"
        )

        for path in file_paths:
            filename = os.path.basename(path)
            size_kb = os.path.getsize(path) / 1024 if os.path.exists(path) else 0
            print(f"   📄 {filename} ({size_kb:.1f} KB)")

        print("\n" + "=" * 70)
        print("🎉 SUCCESS! Your AI-illustrated JWST manga is ready!".center(70))
        print("=" * 70 + "\n")

        return file_paths

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback

        traceback.print_exc()
        return []


# Set your API key
API_KEY = os.getenv("GOOGLE_API_KEY") or "YOUR_API_KEY_HERE"

DEMO_ARTICLE = """Santa Claus (NASA engineer Guy Naylor) poses with NASA’s Artemis II Orion spacecraft and SLS (Space Launch System) rocket in the Vehicle Assembly Building at NASA’s Kennedy Space Center in Florida on Dec. 11, 2025. The Orion spacecraft was stacked atop the SLS in October 2025.

Set to launch in early 2026, the Artemis II test flight will be NASA’s first mission with crew under Artemis. Astronauts on their first flight aboard Orion will confirm all the spacecraft’s systems operate as designed with crew aboard in the actual environment of deep space. Through the Artemis campaign, NASA will send astronauts to explore the Moon for scientific discovery, economic benefits, and to build the foundation for the first crewed missions to Mars – for the benefit of all.

Image credit: NASA/Adeline Morgan

"""

if API_KEY != "YOUR_API_KEY_HERE":
    generate_jwst_manga_comic(
        article_text=DEMO_ARTICLE,
        article_title="Webb Reveals Cassiopeia A",
        gemini_api_key=API_KEY,
        num_pages=5,  # Keep it reasonable - each panel takes time!
        age_group="middle_school",
        output_dir="output",
        generate_images=True,  # Set to True for real AI artwork!
    )
