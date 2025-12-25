#!/usr/bin/env python3
"""
MangaScience-Sensei: Scientific Article to Manga Generator
Transforms scientific articles into epic black-and-white manga narratives
"""

import os
import json
import re
from typing import List, Dict, Optional
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image, ImageDraw, ImageFont
import textwrap
from dataclasses import dataclass
import requests
import base64
from io import BytesIO

load_dotenv()

@dataclass
class MangaPanel:
    panel_number: int
    title: str
    scene_description: str
    character_action: str
    scientific_element: str
    dialogue_text: str
    image_prompt: str
    generated_image: Optional[Image.Image] = None


@dataclass
class MangaStory:
    article_title: str
    protagonist_name: str
    protagonist_description: str
    narrative_beats: List[str]
    panels: List[MangaPanel]


class MangaScienceSensei:
    """
    The legendary manga artist that transforms science into visual stories.
    """
    
    SYSTEM_PROMPT = """You are "MangaScience-Sensei," a legendary Japanese comic artist specializing in 
translating complex scientific articles into dynamic, black-and-white shonen manga.

THE "NANO BANANA" CORE DIRECTIVE: You must invent a personified character based on the primary 
subject of the article (e.g., Webb-kun for JWST, Cas-kun for Cassiopeia A supernova).

This character must appear in almost every image as the narrator and guide.

VISUAL STYLE GUIDELINES:
- Aesthetic: Strictly black and white traditional manga. No color.
- Technique: Screentones (dot patterns) for shading, heavy ink outlines, cross-hatching, dramatic speed lines
- Scientific objects must be rendered in hand-drawn manga style, not photorealistically
- Integrate manga-style speech bubbles, scream balloons, and caption boxes"""

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.text_model = genai.GenerativeModel("gemini-1.5-flash")
        self.api_key = api_key
    
    def create_manga_from_article(
        self, 
        article_text: str, 
        article_title: str = "Scientific Discovery",
        num_panels: int = 4,
        output_dir: str = "manga_output"
    ) -> MangaStory:
        """
        Main pipeline: Article → Analysis → Image Generation → Complete Manga
        """
        
        print("\n" + "="*70)
        print("🎌 MANGASCIENCE-SENSEI ACTIVATED 🎌".center(70))
        print("="*70 + "\n")
        
        os.makedirs(output_dir, exist_ok=True)
        
        # PHASE 1: Analysis & Concept
        print("📋 PHASE 1: ANALYSIS & CONCEPT")
        print("-" * 70)
        
        story = self._phase1_analysis(article_text, article_title, num_panels)
        
        # Display concept for "approval"
        self._display_concept(story)
        
        print("\n✅ Concept approved! Proceeding to image generation...\n")
        
        # PHASE 2: Image Generation
        print("🎨 PHASE 2: IMAGE GENERATION")
        print("-" * 70)
        
        self._phase2_generate_images(story, output_dir)
        
        # Save story details
        self._save_story_data(story, output_dir)
        
        print("\n" + "="*70)
        print("✨ MANGA CREATION COMPLETE! ✨".center(70))
        print("="*70 + "\n")
        print(f"📁 Output saved to: {os.path.abspath(output_dir)}\n")
        
        return story
    
    def _phase1_analysis(
        self, 
        article_text: str, 
        article_title: str,
        num_panels: int
    ) -> MangaStory:
        """Phase 1: Analyze article and create manga concept."""
        
        print("   🔍 Analyzing article with manga-sensei vision...")
        
        analysis_prompt = f"""{self.SYSTEM_PROMPT}

TASK: Analyze this scientific article and create a manga narrative concept.

ARTICLE TITLE: {article_title}
ARTICLE TEXT: {article_text[:4000]}

Respond in JSON format:
{{
    "protagonist_name": "Character name (e.g., Webb-kun, Cas-kun)",
    "protagonist_description": "Detailed manga character design: appearance, costume, special features, personality",
    "narrative_beats": [
        "Beat 1: The Setup - introduce the discovery",
        "Beat 2: The Discovery - the main finding",
        "Beat 3: The Analysis - understanding the data",
        "Beat 4: The Conclusion - implications and wonder"
    ],
    "panels": [
        {{
            "panel_number": 1,
            "title": "Panel title (e.g., 'The Mission Begins!')",
            "scene_description": "What's happening in this scene",
            "character_action": "What the protagonist is doing",
            "scientific_element": "The science being visualized",
            "dialogue_text": "Speech bubble / caption text"
        }}
    ]
}}

Create {num_panels} panels that tell an epic scientific story!"""

        try:
            response = self.text_model.generate_content(analysis_prompt)
            json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
            
            if json_match:
                data = json.loads(json_match.group())
                
                # Build MangaStory object
                panels = []
                for p in data.get("panels", []):
                    panel = MangaPanel(
                        panel_number=p.get("panel_number", len(panels) + 1),
                        title=p.get("title", f"Panel {len(panels) + 1}"),
                        scene_description=p.get("scene_description", ""),
                        character_action=p.get("character_action", ""),
                        scientific_element=p.get("scientific_element", ""),
                        dialogue_text=p.get("dialogue_text", ""),
                        image_prompt=""  # Will generate in next step
                    )
                    panels.append(panel)
                
                story = MangaStory(
                    article_title=article_title,
                    protagonist_name=data.get("protagonist_name", "Science-kun"),
                    protagonist_description=data.get("protagonist_description", "A heroic scientist"),
                    narrative_beats=data.get("narrative_beats", []),
                    panels=panels
                )
                
                return story
                
        except Exception as e:
            print(f"   ⚠️  Analysis error: {e}")
        
        # Fallback
        return self._create_fallback_story(article_title, num_panels)
    
    def _display_concept(self, story: MangaStory):
        """Display the manga concept for review."""
        
        print(f"\n   ✨ PROTAGONIST CHARACTER:")
        print(f"      Name: {story.protagonist_name}")
        print(f"      Design: {story.protagonist_description[:100]}...")
        
        print(f"\n   📖 NARRATIVE STRUCTURE:")
        for i, beat in enumerate(story.narrative_beats, 1):
            print(f"      {i}. {beat}")
        
        print(f"\n   🎬 PANEL SEQUENCE ({len(story.panels)} panels):")
        for panel in story.panels:
            print(f"\n      【Panel {panel.panel_number}: {panel.title}】")
            print(f"         Scene: {panel.scene_description[:60]}...")
            print(f"         Dialogue: \"{panel.dialogue_text[:50]}...\"")
    
    def _phase2_generate_images(self, story: MangaStory, output_dir: str):
        """Phase 2: Generate manga images for each panel."""
        
        for panel in story.panels:
            print(f"\n   🎨 Generating Panel {panel.panel_number}: {panel.title}")
            
            # Create detailed manga prompt
            image_prompt = self._create_manga_prompt(story, panel)
            panel.image_prompt = image_prompt
            
            # Generate image (pass panel so placeholder can include title/dialogue)
            image = self._generate_manga_image(image_prompt, panel)
            panel.generated_image = image
            
            # Save panel
            if image:
                # Sanitize filename
                safe_title = re.sub(r'[^A-Za-z0-9_-]', '_', panel.title)[:40]
                filename = f"panel_{panel.panel_number:02d}_{safe_title}.png"
                filepath = os.path.join(output_dir, filename)
                image.save(filepath)
                print(f"      ✓ Saved: {filename}")
                
                # Save prompt alongside image
                prompt_file = filepath.replace('.png', '_prompt.txt')
                with open(prompt_file, 'w', encoding='utf-8') as f:
                    f.write(f"PANEL {panel.panel_number}: {panel.title}\n")
                    f.write("="*60 + "\n\n")
                    f.write(f"IMAGE PROMPT:\n{image_prompt}\n\n")
                    f.write(f"DIALOGUE:\n{panel.dialogue_text}\n")
            
            # Rate limiting
            import time
            time.sleep(1)
    
    def _create_manga_prompt(self, story: MangaStory, panel: MangaPanel) -> str:
        """Create a detailed manga-style image generation prompt."""
        
        prompt = f"""Professional Japanese manga illustration, black and white ink art style.

CHARACTER: {story.protagonist_name} - {story.protagonist_description}

SCENE: {panel.scene_description}

CHARACTER ACTION: {panel.character_action}

SCIENTIFIC ELEMENT: {panel.scientific_element}

MANGA STYLE SPECIFICATIONS:
- Strictly black and white, no color
- Heavy black ink outlines with varying line weights
- Screentone dot patterns for shading and texture (like classic manga)
- Cross-hatching for depth and shadows
- Dramatic speed lines radiating from action or emotion
- Starbursts and impact effects for dramatic moments
- Dynamic camera angle emphasizing the action
- Manga-style speech bubble with text: "{panel.dialogue_text}"

COMPOSITION:
- {story.protagonist_name} must be prominently featured
- Scientific elements rendered in hand-drawn manga style (not photorealistic)
- Dramatic, dynamic pose conveying energy and passion
- Shonen manga aesthetic - powerful, inspirational, epic

TECHNICAL RENDERING:
- Traditional manga pen and ink technique
- Ben-Day dots/screentones for gray values
- Strong contrast between black and white areas
- Action lines and motion blur for dynamism
- Professional mangaka-level artwork quality

Panel type: Full manga page illustration, ready for publication."""

        return prompt
    
    def _generate_manga_image(self, prompt: str, panel: Optional[MangaPanel] = None) -> Optional[Image.Image]:
        """Generate manga image using Imagen API or create placeholder."""
        
        print(f"      🎨 Calling Imagen API...")
        
        # Try Imagen API
        image = self._try_imagen_api(prompt)
        
        if image:
            return image
        
        # Fallback: Create artistic placeholder
        print(f"      📝 Creating manga-style placeholder...")
        return self._create_manga_placeholder(prompt, panel)
    
    def _try_imagen_api(self, prompt: str) -> Optional[Image.Image]:
        """Try to generate image via Imagen REST API."""
        
        url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-001:predict"
        
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": "4:3",
                "safetyFilterLevel": "block_few",
                "personGeneration": "allow_adult"
            }
        }
        
        try:
            response = requests.post(
                f"{url}?key={self.api_key}",
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if "predictions" in result and len(result["predictions"]) > 0:
                    image_data = result["predictions"][0].get("bytesBase64Encoded")
                    if image_data:
                        image_bytes = base64.b64decode(image_data)
                        return Image.open(BytesIO(image_bytes))
        
        except Exception as e:
            print(f"         API Error: {e}")
        
        return None
    
    def _create_manga_placeholder(self, prompt: str, panel: Optional[MangaPanel] = None) -> Image.Image:
        """Create a manga-style placeholder with detailed prompt info."""
        
        # Create high-res canvas
        img = Image.new('RGB', (1200, 900), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        
        # Manga panel border
        draw.rectangle([20, 20, 1180, 880], outline=(0, 0, 0), width=8)
        draw.rectangle([30, 30, 1170, 870], outline=(0, 0, 0), width=3)
        
        # Title area
        draw.rectangle([40, 40, 1160, 120], fill=(0, 0, 0))
        
        # Load fonts
        try:
            title_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
            body_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
            small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 12)
        except:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Title
        draw.text((600, 80), "[ MANGA PANEL ]", font=title_font, fill=(255, 255, 255), anchor="mm")
        
        # Manga style indicators
        y = 150
        
        # Speed lines effect (manga style)
        center_x, center_y = 600, 450
        for angle in range(0, 360, 15):
            import math
            rad = math.radians(angle)
            start_x = center_x + int(100 * math.cos(rad))
            start_y = center_y + int(100 * math.sin(rad))
            end_x = center_x + int(350 * math.cos(rad))
            end_y = center_y + int(350 * math.sin(rad))
            draw.line([(start_x, start_y), (end_x, end_y)], fill=(220, 220, 220), width=2)
        
        # Central manga frame
        draw.rectangle([300, 250, 900, 650], fill=(240, 240, 240), outline=(0, 0, 0), width=4)
        
        # Extract key info from prompt
        lines = prompt.split('\n')
        character_line = [l for l in lines if 'CHARACTER:' in l]
        scene_line = [l for l in lines if 'SCENE:' in l]
        
        y = 300
        if character_line:
            text = character_line[0][:80]
            wrapped = textwrap.wrap(text, width=50)
            for line in wrapped:
                draw.text((600, y), line, font=body_font, fill=(50, 50, 50), anchor="mm")
                y += 30
        
        y += 20
        if scene_line:
            text = scene_line[0][:100]
            wrapped = textwrap.wrap(text, width=50)
            for line in wrapped:
                draw.text((600, y), line, font=body_font, fill=(80, 80, 80), anchor="mm")
                y += 25
        
        # Manga style label
        draw.text((600, 700), "⚡ MANGA-STYLE RENDERING ⚡", font=title_font, fill=(0, 0, 0), anchor="mm")
        draw.text((600, 750), "Screentones • Speed Lines • Dynamic Composition", 
                 font=body_font, fill=(100, 100, 100), anchor="mm")

        # If panel info provided, render title, panel number and dialogue bubble
        try:
            if panel:
                # Panel number top-left
                pn_text = f"Panel {panel.panel_number}"
                draw.text((320, 260), pn_text, font=body_font, fill=(0, 0, 0), anchor="lm")

                # Panel title centered above frame
                draw.text((600, 230), panel.title, font=body_font, fill=(0, 0, 0), anchor="mm")

                # Dialogue bubble bottom-left inside frame
                bubble_x0, bubble_y0 = 340, 560
                bubble_x1, bubble_y1 = 540, 630
                draw.rounded_rectangle([bubble_x0, bubble_y0, bubble_x1, bubble_y1], radius=12, fill=(255,255,255), outline=(0,0,0), width=2)
                dialogue = (panel.dialogue_text or "")[:240]
                wrapped = textwrap.wrap(dialogue, width=30)
                ty = bubble_y0 + 8
                for line in wrapped:
                    draw.text((bubble_x0+10, ty), line, font=small_font, fill=(0,0,0), anchor="lm")
                    ty += 16
        except Exception:
            pass
        
        # Corner decorations (manga style)
        draw.polygon([(40, 40), (120, 40), (40, 120)], fill=(200, 200, 200))
        draw.polygon([(1160, 40), (1080, 40), (1160, 120)], fill=(200, 200, 200))
        
        # Bottom info
        draw.text((600, 830), "Generated by MangaScience-Sensei", 
                 font=small_font, fill=(150, 150, 150), anchor="mm")
        
        return img
    
    def _save_story_data(self, story: MangaStory, output_dir: str):
        """Save complete story data as JSON."""
        
        story_data = {
            "article_title": story.article_title,
            "protagonist": {
                "name": story.protagonist_name,
                "description": story.protagonist_description
            },
            "narrative_beats": story.narrative_beats,
            "panels": [
                {
                    "panel_number": p.panel_number,
                    "title": p.title,
                    "scene_description": p.scene_description,
                    "character_action": p.character_action,
                    "scientific_element": p.scientific_element,
                    "dialogue_text": p.dialogue_text,
                    "image_prompt": p.image_prompt
                }
                for p in story.panels
            ]
        }
        
        json_path = os.path.join(output_dir, "manga_story_data.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(story_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n   💾 Story data saved: manga_story_data.json")
    
    def _create_fallback_story(self, article_title: str, num_panels: int) -> MangaStory:
        """Create a basic fallback story structure."""
        
        panels = []
        for i in range(1, num_panels + 1):
            panel = MangaPanel(
                panel_number=i,
                title=f"Discovery Chapter {i}",
                scene_description=f"Scene depicting part {i} of the scientific discovery",
                character_action="Character investigates the phenomenon",
                scientific_element=f"Scientific element {i}",
                dialogue_text=f"This is amazing! Let me show you what we found...",
                image_prompt=""
            )
            panels.append(panel)
        
        return MangaStory(
            article_title=article_title,
            protagonist_name="Science-kun",
            protagonist_description="A heroic scientist character with determined eyes",
            narrative_beats=["Setup", "Discovery", "Analysis", "Conclusion"],
            panels=panels
        )


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def generate_science_manga(
    article_text: str,
    article_title: str = "Scientific Discovery",
    api_key: str = None,
    num_panels: int = 4,
    output_dir: str = "manga_output"
) -> MangaStory:
    """
    Generate a complete manga from a scientific article.
    
    Args:
        article_text: The full text of the scientific article
        article_title: Title of the article
        api_key: Google Gemini API key
        num_panels: Number of manga panels to generate (3-6 recommended)
        output_dir: Directory to save the manga panels
    
    Returns:
        MangaStory object with all generated content
    """
    
    if not api_key:
        api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key:
        print("❌ ERROR: No API key provided!")
        print("Set GOOGLE_API_KEY environment variable or pass api_key parameter")
        return None
    
    # Initialize MangaScience-Sensei
    sensei = MangaScienceSensei(api_key)
    
    # Create the manga!
    story = sensei.create_manga_from_article(
        article_text=article_text,
        article_title=article_title,
        num_panels=num_panels,
        output_dir=output_dir
    )
    
    return story


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    
    # Example article
    DEMO_ARTICLE = """
    Webb Reveals Never-Before-Seen Details in Cassiopeia A
    
    The James Webb Space Telescope has captured stunning new views of Cassiopeia A (Cas A), 
    a supernova remnant located 11,000 light-years away. This cosmic structure represents 
    the debris from a massive star that exploded approximately 340 years ago.
    
    Using its infrared instruments, Webb revealed intricate details never seen before. 
    The observations show delicate filaments of gas and dust, bubble-like structures, 
    and complex patterns of material ejecting into space at millions of miles per hour.
    
    The images reveal several groundbreaking discoveries:
    
    1. An unexpectedly complex inner shell showing the explosion was highly asymmetric
    2. Evidence of dust grains forming in the debris field - crucial for understanding 
       how supernovae seed the universe with building blocks for future stars
    3. Chemical signatures of oxygen, sulfur, argon, and neon scattered by the explosion
    4. Different expansion velocities across the remnant, with some regions moving at 
       over 6 million miles per hour
    
    "This is one of the most detailed views of a supernova remnant ever captured," says 
    lead researcher Dr. Sarah Chen. "Webb's infrared vision lets us see through the dust 
    to reveal structures that were completely hidden before."
    
    These observations help astronomers understand how massive stars die and how they 
    enrich the cosmos with heavy elements. Every atom in our bodies was forged in stars 
    like the one that created Cas A.
    """
    
    # Generate manga!
    API_KEY = os.getenv("GOOGLE_API_KEY") or "YOUR_API_KEY_HERE"
    
    if API_KEY != "YOUR_API_KEY_HERE":
        story = generate_science_manga(
            article_text=DEMO_ARTICLE,
            article_title="Webb Reveals Cassiopeia A Supernova Remnant",
            api_key=API_KEY,
            num_panels=4,
            output_dir="manga_output"
        )
        
        if story:
            print(f"\n🎌 MANGA COMPLETE!")
            print(f"   Protagonist: {story.protagonist_name}")
            print(f"   Panels Generated: {len(story.panels)}")
            print(f"   Check the 'manga_output' folder for your manga panels!\n")
    else:
        print("\n⚠️  Please set your GOOGLE_API_KEY environment variable")
        print("   export GOOGLE_API_KEY='your-key-here'\n")
    # Optional: small demo when API key is not provided (uses placeholder art)
    # If you want to run a quick local demo without an API key, uncomment below.
    # my_article = """
    # (Put a short article here)
    # """
    # generate_science_manga(article_text=my_article, article_title="Demo", api_key=None, num_panels=4, output_dir="my_manga")
