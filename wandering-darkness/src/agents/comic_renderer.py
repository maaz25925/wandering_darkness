"""Renders manga comic pages as images."""

from PIL import Image, ImageDraw, ImageFont
import os
from typing import Optional
import textwrap
import random

from models.schemas import MangaComic, ComicPage, ComicPanel, PanelType


class ComicRenderer:
    """
    Renders MangaComic objects into image files.
    Creates manga-style layouts with panels, speech bubbles, and effects.
    """

    # Color schemes
    COLORS = {
        "background": (245, 245, 240),  # Off-white
        "panel_border": (20, 20, 20),  # Near black
        "speech_bubble": (255, 255, 255),
        "thought_bubble": (240, 248, 255),
        "narration_box": (255, 250, 205),
        "text": (20, 20, 20),
        "sound_effect": (255, 50, 50),
        "accent": (70, 130, 180),  # Steel blue
        "space_dark": (10, 10, 30),
        "space_highlight": (100, 100, 180),
    }

    # Page dimensions (A4-ish for manga)
    PAGE_WIDTH = 800
    PAGE_HEIGHT = 1200
    MARGIN = 30
    PANEL_GAP = 15

    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # Try to load fonts
        self.fonts = self._load_fonts()

    def _load_fonts(self) -> dict:
        """Load or create fonts for rendering."""
        fonts = {}

        # Try to load system fonts, fall back to default
        font_sizes = {
            "title": 36,
            "subtitle": 24,
            "dialogue": 16,
            "narration": 14,
            "sound_effect": 28,
            "caption": 12,
        }

        for name, size in font_sizes.items():
            try:
                # Try common font paths
                for font_path in [
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                    "C:/Windows/Fonts/arial.ttf",
                    "C:/Windows/Fonts/Arial.ttf",
                    "/System/Library/Fonts/Helvetica.ttc",
                ]:
                    if os.path.exists(font_path):
                        fonts[name] = ImageFont.truetype(font_path, size)
                        break
                else:
                    fonts[name] = ImageFont.load_default()
            except Exception:
                fonts[name] = ImageFont.load_default()

        return fonts

    def _draw_starfield(self, draw: ImageDraw, size: tuple):
        """Draw a simple starfield background."""
        width, height = size
        random.seed(42)  # Consistent stars

        # Draw stars of varying sizes
        for _ in range(150):
            x = random.randint(0, width)
            y = random.randint(0, height)
            star_size = random.choice([1, 1, 1, 2, 2, 3])
            brightness = random.randint(150, 255)
            color = (brightness, brightness, brightness)

            if star_size == 1:
                draw.point((x, y), fill=color)
            else:
                draw.ellipse(
                    [x - star_size, y - star_size, x + star_size, y + star_size],
                    fill=color,
                )

        # Add a few colored stars (blue/red giants)
        for _ in range(10):
            x = random.randint(0, width)
            y = random.randint(0, height)
            star_size = random.randint(2, 4)
            # Random blue or red tint
            if random.random() > 0.5:
                color = (200, 200, 255)  # Blue
            else:
                color = (255, 200, 200)  # Red
            draw.ellipse(
                [x - star_size, y - star_size, x + star_size, y + star_size], fill=color
            )

    def _draw_centered_text(
        self, draw: ImageDraw, text: str, y: int, font, color: tuple
    ):
        """Draw text centered horizontally."""
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        x = (self.PAGE_WIDTH - text_width) // 2
        draw.text((x, y), text, font=font, fill=color)

    def render_comic(self, comic: MangaComic) -> list[str]:
        """Render all pages of a comic and return file paths."""

        rendered_pages = []

        # Render cover page
        cover_path = self._render_cover(comic)
        rendered_pages.append(cover_path)

        # Render content pages
        for page in comic.pages:
            page_path = self._render_page(page, comic)
            rendered_pages.append(page_path)

        # Render credits/glossary page
        credits_path = self._render_credits_page(comic)
        rendered_pages.append(credits_path)

        return rendered_pages

    def _render_cover(self, comic: MangaComic) -> str:
        """Render the cover page."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["space_dark"]
        )
        draw = ImageDraw.Draw(img)

        # Draw starfield background
        self._draw_starfield(draw, img.size)

        # Draw decorative border
        border_rect = [20, 20, self.PAGE_WIDTH - 20, self.PAGE_HEIGHT - 20]
        draw.rectangle(border_rect, outline=self.COLORS["accent"], width=3)

        # Draw title
        title_y = 200
        self._draw_centered_text(
            draw, comic.title, title_y, self.fonts["title"], (255, 255, 255)
        )

        # Draw subtitle
        self._draw_centered_text(
            draw,
            comic.subtitle,
            title_y + 60,
            self.fonts["subtitle"],
            self.COLORS["accent"],
        )

        # Draw JWST illustration placeholder
        jwst_center_x = self.PAGE_WIDTH // 2
        jwst_center_y = 500

        # Draw hexagonal mirror pattern (simplified JWST representation)
        self._draw_jwst_icon(draw, jwst_center_x, jwst_center_y)

        # Draw article info
        info_y = 750
        wrapped_summary = textwrap.wrap(
            comic.source_article.summary[:150] + "...", width=50
        )
        for i, line in enumerate(wrapped_summary):
            self._draw_centered_text(
                draw, line, info_y + i * 25, self.fonts["caption"], (200, 200, 200)
            )

        # Draw "Based on real JWST discoveries" badge
        badge_y = 950
        draw.rectangle([200, badge_y, 600, badge_y + 50], fill=self.COLORS["accent"])
        self._draw_centered_text(
            draw,
            "Based on Real JWST Discoveries",
            badge_y + 15,
            self.fonts["dialogue"],
            (255, 255, 255),
        )

        # Draw fact-check status
        verified_count = sum(1 for r in comic.fact_check_results if r.verified)
        total_count = len(comic.fact_check_results)
        status_text = f"✓ {verified_count}/{total_count} claims verified"
        self._draw_centered_text(
            draw, status_text, 1050, self.fonts["caption"], (100, 255, 100)
        )

        # Draw credits
        self._draw_centered_text(
            draw,
            "A Wandering Darkness Production",
            1100,
            self.fonts["caption"],
            (150, 150, 150),
        )

        # Save
        cover_path = os.path.join(self.output_dir, "page_00_cover.png")
        img.save(cover_path)
        return cover_path

    def _draw_jwst_icon(self, draw: ImageDraw, center_x: int, center_y: int):
        """Draw a simplified JWST telescope icon."""

        # Main hexagonal mirror (simplified as circle with hex pattern)
        mirror_radius = 80
        draw.ellipse(
            [
                center_x - mirror_radius,
                center_y - mirror_radius,
                center_x + mirror_radius,
                center_y + mirror_radius,
            ],
            outline=self.COLORS["accent"],
            width=3,
        )

        # Inner hexagon pattern
        inner_radius = 50
        draw.ellipse(
            [
                center_x - inner_radius,
                center_y - inner_radius,
                center_x + inner_radius,
                center_y + inner_radius,
            ],
            outline=(200, 180, 100),
            width=2,
        )

        # Central point
        draw.ellipse(
            [center_x - 10, center_y - 10, center_x + 10, center_y + 10],
            fill=(255, 220, 100),
        )

        # Sunshield (triangle below)
        shield_points = [
            (center_x, center_y + mirror_radius + 20),
            (center_x - 100, center_y + mirror_radius + 120),
            (center_x + 100, center_y + mirror_radius + 120),
        ]
        draw.polygon(shield_points, outline=self.COLORS["accent"], width=2)

        # Struts
        draw.line(
            [
                (center_x - mirror_radius - 30, center_y - 30),
                (center_x - mirror_radius, center_y),
            ],
            fill=self.COLORS["accent"],
            width=2,
        )
        draw.line(
            [
                (center_x + mirror_radius + 30, center_y - 30),
                (center_x + mirror_radius, center_y),
            ],
            fill=self.COLORS["accent"],
            width=2,
        )

    def _render_page(self, page: ComicPage, comic: MangaComic) -> str:
        """Render a single comic page."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["background"]
        )
        draw = ImageDraw.Draw(img)

        # Calculate panel layout
        panel_rects = self._calculate_panel_layout(page)

        # Draw each panel
        for panel, rect in zip(page.panels, panel_rects):
            self._draw_panel(draw, panel, rect)

        # Draw page number
        draw.text(
            (self.PAGE_WIDTH - 50, self.PAGE_HEIGHT - 30),
            str(page.page_number),
            font=self.fonts["caption"],
            fill=self.COLORS["text"],
        )

        # Save
        page_path = os.path.join(self.output_dir, f"page_{page.page_number:02d}.png")
        img.save(page_path)
        return page_path

    def _calculate_panel_layout(self, page: ComicPage) -> list[tuple]:
        """Calculate panel positions based on layout type and panel count."""

        num_panels = len(page.panels)
        usable_width = self.PAGE_WIDTH - (2 * self.MARGIN)
        usable_height = self.PAGE_HEIGHT - (2 * self.MARGIN)

        rects = []

        if num_panels == 1:
            # Full page splash
            rects.append(
                (
                    self.MARGIN,
                    self.MARGIN,
                    self.PAGE_WIDTH - self.MARGIN,
                    self.PAGE_HEIGHT - self.MARGIN,
                )
            )

        elif num_panels == 2:
            # Two horizontal panels
            panel_height = (usable_height - self.PANEL_GAP) // 2
            rects.append(
                (
                    self.MARGIN,
                    self.MARGIN,
                    self.PAGE_WIDTH - self.MARGIN,
                    self.MARGIN + panel_height,
                )
            )
            rects.append(
                (
                    self.MARGIN,
                    self.MARGIN + panel_height + self.PANEL_GAP,
                    self.PAGE_WIDTH - self.MARGIN,
                    self.PAGE_HEIGHT - self.MARGIN,
                )
            )

        elif num_panels == 3:
            # One large panel on top, two below
            top_height = usable_height // 2
            bottom_height = usable_height - top_height - self.PANEL_GAP
            panel_width = (usable_width - self.PANEL_GAP) // 2

            rects.append(
                (
                    self.MARGIN,
                    self.MARGIN,
                    self.PAGE_WIDTH - self.MARGIN,
                    self.MARGIN + top_height,
                )
            )
            rects.append(
                (
                    self.MARGIN,
                    self.MARGIN + top_height + self.PANEL_GAP,
                    self.MARGIN + panel_width,
                    self.PAGE_HEIGHT - self.MARGIN,
                )
            )
            rects.append(
                (
                    self.MARGIN + panel_width + self.PANEL_GAP,
                    self.MARGIN + top_height + self.PANEL_GAP,
                    self.PAGE_WIDTH - self.MARGIN,
                    self.PAGE_HEIGHT - self.MARGIN,
                )
            )

        elif num_panels == 4:
            # 2x2 grid
            panel_width = (usable_width - self.PANEL_GAP) // 2
            panel_height = (usable_height - self.PANEL_GAP) // 2

            positions = [(0, 0), (1, 0), (0, 1), (1, 1)]

            for col, row in positions:
                x1 = self.MARGIN + col * (panel_width + self.PANEL_GAP)
                y1 = self.MARGIN + row * (panel_height + self.PANEL_GAP)
                x2 = x1 + panel_width
                y2 = y1 + panel_height
                rects.append((x1, y1, x2, y2))

        elif num_panels >= 5:
            # Dynamic layout: rows of panels
            total_rows = (num_panels + 1) // 2  # 2 panels per row, roughly
            row_height = (
                usable_height - (total_rows - 1) * self.PANEL_GAP
            ) // total_rows

            y = self.MARGIN
            panel_index = 0

            while panel_index < num_panels:
                panels_in_row = min(2, num_panels - panel_index)
                pw = (
                    usable_width - (panels_in_row - 1) * self.PANEL_GAP
                ) // panels_in_row

                for i in range(panels_in_row):
                    x = self.MARGIN + i * (pw + self.PANEL_GAP)
                    rects.append((x, y, x + pw, y + row_height))
                    panel_index += 1

                y += row_height + self.PANEL_GAP

        return rects

    def _draw_panel(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw a single panel with all its contents."""

        x1, y1, x2, y2 = rect

        # Draw panel background based on mood/type
        bg_color = self._get_panel_background(panel)
        draw.rectangle(rect, fill=bg_color)

        # Draw panel border
        border_width = 3 if panel.panel_type == PanelType.REVELATION else 2
        draw.rectangle(rect, outline=self.COLORS["panel_border"], width=border_width)

        # Draw scene description as placeholder
        self._draw_scene_placeholder(draw, panel, rect)

        # Draw dialogue bubbles
        self._draw_dialogue(draw, panel, rect)

        # Draw sound effects
        self._draw_sound_effects(draw, panel, rect)

        # Draw educational note if present
        if panel.educational_content:
            self._draw_educational_note(draw, panel, rect)

    def _get_panel_background(self, panel: ComicPanel) -> tuple:
        """Get background color based on panel mood/type."""

        mood_colors = {
            "excitement": (255, 250, 240),
            "wonder": (240, 248, 255),
            "dramatic": (255, 245, 238),
            "thoughtful": (245, 245, 250),
            "awe": (240, 255, 255),
            "hopeful": (255, 255, 240),
            "focused": (248, 248, 255),
            "warm": (255, 250, 240),
            "curious": (245, 250, 255),
            "inspired": (255, 252, 240),
            "educational": (248, 255, 248),
            "discovery": (255, 248, 240),
            "profound": (245, 245, 255),
            "expansive": (240, 248, 255),
            "neutral": (250, 250, 250),
        }

        if panel.panel_type == PanelType.ESTABLISHING:
            return (230, 235, 250)  # Slight blue tint
        elif panel.panel_type == PanelType.REVELATION:
            return (255, 250, 235)  # Golden tint

        return mood_colors.get(panel.mood, self.COLORS["background"])

    def _draw_scene_placeholder(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw a placeholder representing the scene."""

        x1, y1, x2, y2 = rect
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        # Draw scene description in center
        scene_text = (
            panel.scene_description[:50] + "..."
            if len(panel.scene_description) > 50
            else panel.scene_description
        )
        wrapped = textwrap.wrap(scene_text, width=25)

        # Draw in a box
        text_y = center_y - len(wrapped) * 10
        for line in wrapped:
            bbox = draw.textbbox((0, 0), line, font=self.fonts["caption"])
            text_width = bbox[2] - bbox[0]
            draw.text(
                (center_x - text_width // 2, text_y),
                line,
                font=self.fonts["caption"],
                fill=(150, 150, 150),
            )
            text_y += 20

        # Draw character indicators
        if panel.characters_present:
            char_y = y2 - 60
            char_text = "Characters: " + ", ".join(panel.characters_present[:3])
            draw.text(
                (x1 + 10, char_y),
                char_text,
                font=self.fonts["caption"],
                fill=(100, 100, 100),
            )

        # Draw camera angle indicator
        angle_text = f"[{panel.camera_angle.upper()}]"
        draw.text(
            (x1 + 10, y1 + 10),
            angle_text,
            font=self.fonts["caption"],
            fill=(120, 120, 120),
        )

    def _draw_dialogue(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw speech bubbles and dialogue."""

        x1, y1, x2, y2 = rect
        panel_width = x2 - x1
        panel_height = y2 - y1

        # Position bubbles based on number of dialogue items
        num_dialogues = len(panel.dialogue)
        if num_dialogues == 0:
            return

        bubble_height = min(80, (panel_height - 40) // max(num_dialogues, 1))
        current_y = y1 + 30

        for i, dialogue in enumerate(panel.dialogue):
            character = dialogue.get("character", "")
            text = dialogue.get("text", "")
            bubble_type = dialogue.get("bubble_type", "speech")

            if not text:
                continue

            # Alternate bubble positions (left/right)
            if i % 2 == 0:
                bubble_x = x1 + 20
                bubble_width = panel_width * 0.6
            else:
                bubble_width = panel_width * 0.6
                bubble_x = x2 - bubble_width - 20

            # Draw the bubble
            bubble_rect = [
                bubble_x,
                current_y,
                bubble_x + bubble_width,
                current_y + bubble_height,
            ]

            self._draw_speech_bubble(draw, bubble_rect, text, character, bubble_type)

            current_y += bubble_height + 10

            # Don't overflow panel
            if current_y + bubble_height > y2 - 20:
                break

    def _draw_speech_bubble(
        self, draw: ImageDraw, rect: list, text: str, character: str, bubble_type: str
    ):
        """Draw a single speech bubble."""

        x1, y1, x2, y2 = rect

        # Choose colors based on bubble type
        if bubble_type == "thought":
            fill_color = self.COLORS["thought_bubble"]
            outline_color = (180, 180, 200)
        elif bubble_type == "narration":
            fill_color = self.COLORS["narration_box"]
            outline_color = (180, 160, 100)
        else:  # speech
            fill_color = self.COLORS["speech_bubble"]
            outline_color = self.COLORS["panel_border"]

        # Draw bubble shape
        if bubble_type == "narration":
            # Rectangle for narration
            draw.rectangle(rect, fill=fill_color, outline=outline_color, width=2)
        elif bubble_type == "thought":
            # Cloud-like shape for thoughts (simplified as rounded rectangle)
            draw.rounded_rectangle(
                rect, radius=15, fill=fill_color, outline=outline_color, width=1
            )
            # Draw small circles for thought trail
            trail_x = x1 + 20
            trail_y = y2 + 5
            for size in [8, 5, 3]:
                draw.ellipse(
                    [trail_x - size, trail_y - size, trail_x + size, trail_y + size],
                    fill=fill_color,
                    outline=outline_color,
                )
                trail_x += 10
                trail_y += 8
        else:
            # Speech bubble with pointer
            draw.rounded_rectangle(
                rect, radius=10, fill=fill_color, outline=outline_color, width=2
            )
            # Draw pointer triangle
            pointer = [(x1 + 30, y2), (x1 + 20, y2 + 15), (x1 + 50, y2)]
            draw.polygon(pointer, fill=fill_color, outline=outline_color)

        # Draw character name
        if character and character != "narration":
            name_text = f"{character}:"
            draw.text(
                (x1 + 10, y1 + 5),
                name_text,
                font=self.fonts["caption"],
                fill=self.COLORS["accent"],
            )
            text_start_y = y1 + 22
        else:
            text_start_y = y1 + 8

        # Draw text (wrapped)
        max_chars = int((x2 - x1 - 20) / 7)  # Approximate characters per line
        wrapped_text = textwrap.wrap(text, width=max(max_chars, 10))

        for j, line in enumerate(wrapped_text[:3]):  # Max 3 lines
            draw.text(
                (x1 + 10, text_start_y + j * 18),
                line,
                font=self.fonts["dialogue"],
                fill=self.COLORS["text"],
            )

    def _draw_sound_effects(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw manga-style sound effects."""

        if not panel.sound_effects:
            return

        x1, y1, x2, y2 = rect

        # Position sound effects in dynamic locations
        positions = [(x2 - 80, y1 + 20), (x1 + 20, y1 + 40), (x2 - 100, y2 - 60)]

        for i, effect in enumerate(panel.sound_effects[:3]):
            pos = positions[i % len(positions)]

            # Draw with slight rotation effect (simulated with offset shadow)
            # Shadow
            draw.text(
                (pos[0] + 2, pos[1] + 2),
                effect.upper(),
                font=self.fonts["sound_effect"],
                fill=(50, 50, 50),
            )
            # Main text
            draw.text(
                pos,
                effect.upper(),
                font=self.fonts["sound_effect"],
                fill=self.COLORS["sound_effect"],
            )

    def _draw_educational_note(self, draw: ImageDraw, panel: ComicPanel, rect: tuple):
        """Draw educational content as a small note."""

        x1, y1, x2, y2 = rect

        # Draw in bottom corner
        note_text = "💡 " + panel.educational_content[:60]
        if len(panel.educational_content) > 60:
            note_text += "..."

        wrapped = textwrap.wrap(note_text, width=30)

        note_height = len(wrapped) * 15 + 10
        note_rect = [x1 + 5, y2 - note_height - 5, x1 + 200, y2 - 5]

        # Semi-transparent background
        draw.rectangle(note_rect, fill=(255, 255, 220), outline=(200, 180, 100))

        for j, line in enumerate(wrapped):
            draw.text(
                (x1 + 10, y2 - note_height + j * 15),
                line,
                font=self.fonts["caption"],
                fill=(80, 80, 60),
            )

    def _render_credits_page(self, comic: MangaComic) -> str:
        """Render the credits and glossary page."""

        img = Image.new(
            "RGB", (self.PAGE_WIDTH, self.PAGE_HEIGHT), self.COLORS["background"]
        )
        draw = ImageDraw.Draw(img)

        # Draw border
        draw.rectangle(
            [20, 20, self.PAGE_WIDTH - 20, self.PAGE_HEIGHT - 20],
            outline=self.COLORS["accent"],
            width=2,
        )

        y = 50

        # Title
        self._draw_centered_text(
            draw, "Learning Guide", y, self.fonts["title"], self.COLORS["text"]
        )
        y += 60

        # Learning Objectives
        draw.text(
            (50, y),
            "📚 Learning Objectives:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        for obj in comic.learning_objectives:
            wrapped = textwrap.wrap(f"• {obj}", width=60)
            for line in wrapped:
                draw.text(
                    (70, y), line, font=self.fonts["dialogue"], fill=self.COLORS["text"]
                )
                y += 22
            y += 5

        y += 20

        # Glossary
        draw.text(
            (50, y),
            "📖 Glossary:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        for term, definition in list(comic.glossary.items())[:6]:
            draw.text(
                (70, y),
                f"{term.title()}:",
                font=self.fonts["dialogue"],
                fill=self.COLORS["accent"],
            )
            y += 20
            wrapped = textwrap.wrap(definition, width=55)
            for line in wrapped:
                draw.text(
                    (90, y), line, font=self.fonts["caption"], fill=self.COLORS["text"]
                )
                y += 18
            y += 10

        y += 20

        # Fact Check Summary
        draw.text(
            (50, y),
            "✓ Fact Check Summary:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 35

        verified = sum(1 for r in comic.fact_check_results if r.verified)
        total = len(comic.fact_check_results)
        avg_conf = (
            sum(r.confidence for r in comic.fact_check_results) / total
            if total > 0
            else 0
        )

        draw.text(
            (70, y),
            f"• Claims verified: {verified}/{total}",
            font=self.fonts["dialogue"],
            fill=self.COLORS["text"],
        )
        y += 25
        draw.text(
            (70, y),
            f"• Average confidence: {avg_conf:.0%}",
            font=self.fonts["dialogue"],
            fill=self.COLORS["text"],
        )
        y += 40

        # Source
        draw.text(
            (50, y),
            "🔗 Source:",
            font=self.fonts["subtitle"],
            fill=self.COLORS["accent"],
        )
        y += 30

        source_url = comic.source_article.source_url
        wrapped_url = textwrap.wrap(source_url, width=50)
        for line in wrapped_url:
            draw.text((70, y), line, font=self.fonts["caption"], fill=(70, 130, 180))
            y += 18

        y += 30

        # Credits
        draw.text(
            (50, y), "Credits:", font=self.fonts["subtitle"], fill=self.COLORS["accent"]
        )
        y += 30
        draw.text(
            (70, y),
            "Generated by Wandering Darkness",
            font=self.fonts["dialogue"],
            fill=self.COLORS["text"],
        )
        y += 25
        draw.text(
            (70, y),
            "Powered by JWST Data & Gemini AI",
            font=self.fonts["dialogue"],
            fill=self.COLORS["text"],
        )
        y += 25
        draw.text(
            (70, y),
            f"Article Date: {comic.source_article.publication_date}",
            font=self.fonts["caption"],
            fill=(100, 100, 100),
        )

        # Footer
        self._draw_centered_text(
            draw,
            "Keep exploring the cosmos! 🚀",
            self.PAGE_HEIGHT - 60,
            self.fonts["subtitle"],
            self.COLORS["accent"],
        )

        # Save
        credits_path = os.path.join(
            self.output_dir, f"page_{len(comic.pages) + 1:02d}_credits.png"
        )
        img.save(credits_path)
        return credits_path


class ASCIIComicRenderer:
    """
    Alternative renderer that outputs ASCII art comics.
    Useful for terminal display or when PIL is not available.
    """

    def render_comic(self, comic: MangaComic) -> str:
        """Render comic as ASCII art."""

        output = []

        # Cover
        output.append(self._render_ascii_cover(comic))

        # Pages
        for page in comic.pages:
            output.append(self._render_ascii_page(page))

        # Credits
        output.append(self._render_ascii_credits(comic))

        return "\n\n".join(output)

    def _render_ascii_cover(self, comic: MangaComic) -> str:
        """Render ASCII cover page."""

        width = 70

        lines = [
            "╔" + "═" * (width - 2) + "╗",
            "║" + " " * (width - 2) + "║",
            "║" + comic.title[: width - 4].center(width - 2) + "║",
            "║" + comic.subtitle[: width - 4].center(width - 2) + "║",
            "║" + " " * (width - 2) + "║",
            "║" + "   ████████████████████   ".center(width - 2) + "║",
            "║" + "   ██  JWST  ██████████   ".center(width - 2) + "║",
            "║" + "   ██  ◉──◉  ██  ════ █   ".center(width - 2) + "║",
            "║" + "   ██████████████████ █   ".center(width - 2) + "║",
            "║" + "   █████████████████████   ".center(width - 2) + "║",
            "║" + " " * (width - 2) + "║",
        ]

        # Add summary
        summary = comic.source_article.summary[:60] + "..."
        lines.append("║" + summary.center(width - 2) + "║")
        lines.append("║" + " " * (width - 2) + "║")

        # Fact check status
        verified = sum(1 for r in comic.fact_check_results if r.verified)
        total = len(comic.fact_check_results)
        status = f"✓ {verified}/{total} claims verified"
        lines.append("║" + status.center(width - 2) + "║")
        lines.append("║" + " " * (width - 2) + "║")
        lines.append("║" + "A Wandering Darkness Production".center(width - 2) + "║")
        lines.append("╚" + "═" * (width - 2) + "╝")

        return "\n".join(lines)

    def _render_ascii_page(self, page: ComicPage) -> str:
        """Render a single page as ASCII."""

        width = 70
        lines = [
            f"{'═' * width}",
            f" PAGE {page.page_number} ".center(width, "─"),
            "═" * width,
        ]

        for panel in page.panels:
            lines.extend(self._render_ascii_panel(panel, width))
            lines.append("─" * width)

        return "\n".join(lines)

    def _render_ascii_panel(self, panel: ComicPanel, width: int) -> list[str]:
        """Render a single panel as ASCII."""

        lines = []

        # Panel header
        panel_type = panel.panel_type.value.upper()
        camera = panel.camera_angle.upper()
        header = f"[{panel.panel_number}] {panel_type} | {camera}"
        lines.append(header)
        lines.append("")

        # Scene description
        scene = textwrap.wrap(f"Scene: {panel.scene_description}", width=width - 4)
        for line in scene:
            lines.append(f"  {line}")
        lines.append("")

        # Characters
        if panel.characters_present:
            chars = ", ".join(panel.characters_present)
            lines.append(f"  Characters: {chars}")
            lines.append("")

        # Dialogue
        for dialogue in panel.dialogue:
            char = dialogue.get("character", "???")
            text = dialogue.get("text", "")
            bubble_type = dialogue.get("bubble_type", "speech")

            if bubble_type == "thought":
                bubble_char = "○"
            elif bubble_type == "narration":
                bubble_char = "▣"
            else:
                bubble_char = "◯"

            wrapped = textwrap.wrap(text, width=width - 15)
            if wrapped:
                lines.append(f"  {bubble_char} {char}: {wrapped[0]}")
                for line in wrapped[1:]:
                    lines.append(f"      {line}")

        # Sound effects
        if panel.sound_effects:
            effects = " ".join([f"*{e}*" for e in panel.sound_effects])
            lines.append(f"  SFX: {effects}")

        # Educational note
        if panel.educational_content:
            lines.append("")
            note = textwrap.wrap(f"💡 {panel.educational_content}", width=width - 4)
            for line in note:
                lines.append(f"  {line}")

        return lines

    def _render_ascii_credits(self, comic: MangaComic) -> str:
        """Render ASCII credits page."""

        width = 70
        lines = [
            "╔" + "═" * (width - 2) + "╗",
            "║" + " LEARNING GUIDE ".center(width - 2) + "║",
            "╠" + "═" * (width - 2) + "╣",
            "║" + " " * (width - 2) + "║",
            "║" + " 📚 Learning Objectives:".ljust(width - 2) + "║",
        ]

        for obj in comic.learning_objectives:
            wrapped = textwrap.wrap(f"  • {obj}", width=width - 4)
            for line in wrapped:
                lines.append("║" + line.ljust(width - 2) + "║")

        lines.append("║" + " " * (width - 2) + "║")
        lines.append("║" + " 📖 Key Terms:".ljust(width - 2) + "║")

        for term, definition in list(comic.glossary.items())[:4]:
            term_line = f"  {term.title()}: {definition[:40]}..."
            lines.append("║" + term_line.ljust(width - 2) + "║")

        lines.append("║" + " " * (width - 2) + "║")

        verified = sum(1 for r in comic.fact_check_results if r.verified)
        total = len(comic.fact_check_results)
        lines.append(
            "║"
            + f" ✓ Fact Check: {verified}/{total} claims verified".ljust(width - 2)
            + "║"
        )

        lines.append("║" + " " * (width - 2) + "║")
        source_line = f" 🔗 Source: {comic.source_article.source_url[:45]}..."
        lines.append("║" + source_line.ljust(width - 2) + "║")
        lines.append("║" + " " * (width - 2) + "║")
        lines.append("║" + " Generated by Wandering Darkness".center(width - 2) + "║")
        lines.append("║" + " Keep exploring the cosmos! 🚀".center(width - 2) + "║")
        lines.append("╚" + "═" * (width - 2) + "╝")

        return "\n".join(lines)
