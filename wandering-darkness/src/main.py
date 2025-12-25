"""
Wandering Darkness - JWST Manga Comic Generator

Main entry point for generating manga-style educational comics
from James Webb Space Telescope discoveries.
"""

import argparse
import os
import sys
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.schemas import AgeGroup, MangaComic
from agents.jwst_fetcher import JWSTFetcher, get_demo_article
from agents.fact_checker import FactChecker
from agents.story_generator import StoryGenerator
from agents.comic_renderer import ComicRenderer, ASCIIComicRenderer


def print_banner():
    """Print the application banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════════════╗
    ║                                                                  ║
    ║   ██╗    ██╗ █████╗ ███╗   ██╗██████╗ ███████╗██████╗ ██╗███╗   ██╗ ██████╗  ║
    ║   ██║    ██║██╔══██╗████╗  ██║██╔══██╗██╔════╝██╔══██╗██║████╗  ██║██╔════╝  ║
    ║   ██║ █╗ ██║███████║██╔██╗ ██║██║  ██║█████╗  ██████╔╝██║██╔██╗ ██║██║  ███╗ ║
    ║   ██║███╗██║██╔══██║██║╚██╗██║██║  ██║██╔══╝  ██╔══██╗██║██║╚██╗██║██║   ██║ ║
    ║   ╚███╔███╔╝██║  ██║██║ ╚████║██████╔╝███████╗██║  ██║██║██║ ╚████║╚██████╔╝ ║
    ║    ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝ ╚═════╝  ║
    ║                                                                  ║
    ║          ██████╗  █████╗ ██████╗ ██╗  ██╗███╗   ██╗███████╗███████╗███████╗  ║
    ║          ██╔══██╗██╔══██╗██╔══██╗██║ ██╔╝████╗  ██║██╔════╝██╔════╝██╔════╝  ║
    ║          ██║  ██║███████║██████╔╝█████╔╝ ██╔██╗ ██║█████╗  ███████╗███████╗  ║
    ║          ██║  ██║██╔══██║██╔══██╗██╔═██╗ ██║╚██╗██║██╔══╝  ╚════██║╚════██║  ║
    ║          ██████╔╝██║  ██║██║  ██║██║  ██╗██║ ╚████║███████╗███████║███████║  ║
    ║          ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝╚══════╝╚══════╝  ║
    ║                                                                  ║
    ║              JWST Educational Manga Comic Generator              ║
    ║                                                                  ║
    ╚══════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def generate_comic(
    topic: str = None,
    age_group: str = "middle_school",
    num_pages: int = 4,
    output_format: str = "image",
    output_dir: str = "output",
    use_demo: bool = False,
    api_key: str = None,
) -> MangaComic:
    """
    Generate a manga comic from JWST discoveries.

    Args:
        topic: Specific topic to search for, or None for latest
        age_group: Target age group (elementary, middle_school, high_school, adult)
        num_pages: Number of comic pages to generate
        output_format: 'image' for PNG files, 'ascii' for terminal output
        output_dir: Directory to save output files
        use_demo: Use demo article instead of fetching live data
        api_key: Google API key for Gemini (optional)

    Returns:
        MangaComic object with all generated content
    """

    print("\n🚀 Starting Wandering Darkness Comic Generator...\n")

    # Initialize agents
    print("📡 Initializing agents...")
    fetcher = JWSTFetcher()
    fact_checker = FactChecker(api_key=api_key)
    story_generator = StoryGenerator(api_key=api_key)

    if output_format == "image":
        renderer = ComicRenderer(output_dir=output_dir)
    else:
        renderer = ASCIIComicRenderer()

    # Fetch article
    print("\n📰 Fetching JWST article...")
    if use_demo:
        print("   Using demo article (offline mode)")
        article = get_demo_article()
    elif topic:
        print(f"   Searching for topic: {topic}")
        article = fetcher.fetch_article_by_topic(topic)
        if not article:
            print("   Topic not found, using demo article")
            article = get_demo_article()
    else:
        print("   Fetching latest articles...")
        articles = fetcher.fetch_latest_articles(limit=1)
        article = articles[0] if articles else get_demo_article()

    print(f"   ✓ Article: {article.title}")
    print(f"   ✓ Source: {article.source_url}")
    print(f"   ✓ Found {len(article.scientific_claims)} scientific claims")

    # Fact check
    print("\n🔍 Fact-checking claims...")
    fact_results = fact_checker.cross_check_article(article)

    verified = sum(1 for r in fact_results if r.verified)
    print(f"   ✓ Verified: {verified}/{len(fact_results)} claims")

    # Print fact check report
    report = fact_checker.generate_verification_report(fact_results)
    print(report)

    # Parse age group
    age_group_enum = AgeGroup[age_group.upper()]
    print(f"\n🎯 Target audience: {age_group_enum.value}")

    # Generate story
    print("\n📝 Generating manga story...")
    comic = story_generator.generate_manga(
        article=article,
        fact_checks=fact_results,
        age_group=age_group_enum,
        num_pages=num_pages,
    )
    print(f"   ✓ Generated {len(comic.pages)} pages")
    print(f"   ✓ Characters: {', '.join([c.name for c in comic.characters])}")
    print(f"   ✓ Learning objectives: {len(comic.learning_objectives)}")

    # Render comic
    print(f"\n🎨 Rendering comic ({output_format} format)...")

    if output_format == "image":
        file_paths = renderer.render_comic(comic)
        print(f"   ✓ Saved {len(file_paths)} files to {output_dir}/")
        for path in file_paths:
            print(f"      - {os.path.basename(path)}")
    else:
        ascii_output = renderer.render_comic(comic)
        print("\n" + "=" * 70)
        print(ascii_output)
        print("=" * 70)

        # Also save to file
        ascii_path = os.path.join(output_dir, "comic_ascii.txt")
        os.makedirs(output_dir, exist_ok=True)
        with open(ascii_path, "w", encoding="utf-8") as f:
            f.write(ascii_output)
        print(f"\n   ✓ ASCII version saved to {ascii_path}")

    print("\n✨ Comic generation complete!")

    return comic


def main():
    """Main entry point with CLI argument parsing."""

    # Load environment variables
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Wandering Darkness - Generate manga-style comics from JWST discoveries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Generate from latest JWST news
  python main.py --topic "exoplanet"      # Search for exoplanet articles
  python main.py --demo                   # Use demo article (offline)
  python main.py --age elementary         # For younger audience
  python main.py --format ascii           # Terminal-friendly output
  python main.py --pages 6                # Generate 6-page comic
        """,
    )

    parser.add_argument(
        "--topic",
        "-t",
        type=str,
        help="Specific topic to search for (e.g., 'galaxy', 'exoplanet', 'nebula')",
    )

    parser.add_argument(
        "--age",
        "-a",
        type=str,
        choices=["elementary", "middle_school", "high_school", "adult"],
        default="middle_school",
        help="Target age group (default: middle_school)",
    )

    parser.add_argument(
        "--pages",
        "-p",
        type=int,
        default=4,
        choices=range(2, 11),
        metavar="[2-10]",
        help="Number of comic pages to generate (default: 4)",
    )

    parser.add_argument(
        "--format",
        "-f",
        type=str,
        choices=["image", "ascii"],
        default="image",
        help="Output format: 'image' for PNG files, 'ascii' for terminal (default: image)",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default="output",
        help="Output directory for generated files (default: output)",
    )

    parser.add_argument(
        "--demo",
        "-d",
        action="store_true",
        help="Use demo article instead of fetching live data",
    )

    parser.add_argument(
        "--api-key",
        type=str,
        help="Google API key for Gemini (or set GOOGLE_API_KEY env var)",
    )

    parser.add_argument(
        "--quiet", "-q", action="store_true", help="Suppress banner and reduce output"
    )

    args = parser.parse_args()

    if not args.quiet:
        print_banner()

    # Get API key from args or environment
    api_key = args.api_key or os.getenv("GOOGLE_API_KEY")

    if not api_key:
        print("\n⚠️  Note: No GOOGLE_API_KEY found. Using template-based generation.")
        print("   For AI-powered stories, set GOOGLE_API_KEY environment variable.")

    try:
        comic = generate_comic(
            topic=args.topic,
            age_group=args.age,
            num_pages=args.pages,
            output_format=args.format,
            output_dir=args.output,
            use_demo=args.demo,
            api_key=api_key,
        )

        print(f"\n📚 Comic Title: {comic.title}")
        print(f"📊 Total Panels: {sum(len(p.panels) for p in comic.pages)}")
        print(f"📖 Glossary Terms: {len(comic.glossary)}")

        return 0

    except KeyboardInterrupt:
        print("\n\n⚠️  Generation cancelled by user.")
        return 1
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
