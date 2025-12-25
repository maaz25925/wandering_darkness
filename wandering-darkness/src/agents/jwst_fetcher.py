"""Agent for fetching JWST articles and data."""

import requests
from bs4 import BeautifulSoup
import feedparser
from datetime import datetime
from typing import Optional
import re
import json

from models.schemas import JWSTArticle


class JWSTFetcher:
    """Fetches and parses JWST news and discoveries."""

    JWST_SOURCES = {
        "nasa_jwst": "https://blogs.nasa.gov/webb/feed/",
        "stsci_news": "https://webbtelescope.org/news/news-releases",
        "esa_webb": "https://esawebb.org/news/",
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "WanderingDarkness-EducationalBot/1.0"}
        )

    def fetch_latest_articles(self, limit: int = 5) -> list[JWSTArticle]:
        """Fetch latest JWST articles from multiple sources."""
        articles = []

        # Fetch from NASA Webb Blog RSS
        try:
            nasa_articles = self._fetch_nasa_rss(limit)
            articles.extend(nasa_articles)
        except Exception as e:
            print(f"Error fetching NASA RSS: {e}")

        # Fetch from STScI
        try:
            stsci_articles = self._fetch_stsci_news(limit)
            articles.extend(stsci_articles)
        except Exception as e:
            print(f"Error fetching STScI: {e}")

        return articles[:limit]

    def _fetch_nasa_rss(self, limit: int) -> list[JWSTArticle]:
        """Fetch articles from NASA Webb blog RSS feed."""
        articles = []
        feed = feedparser.parse(self.JWST_SOURCES["nasa_jwst"])

        for entry in feed.entries[:limit]:
            # Clean HTML from summary
            summary = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text()

            # Extract images from content
            image_urls = []
            if "content" in entry:
                for content in entry.content:
                    soup = BeautifulSoup(content.value, "html.parser")
                    for img in soup.find_all("img"):
                        if img.get("src"):
                            image_urls.append(img["src"])

            # Fetch full article content
            full_text = self._fetch_full_article(entry.link)

            # Extract scientific claims
            claims = self._extract_scientific_claims(full_text)

            article = JWSTArticle(
                title=entry.title,
                summary=summary[:500],
                full_text=full_text,
                source_url=entry.link,
                publication_date=entry.get("published", str(datetime.now())),
                image_urls=image_urls,
                keywords=self._extract_keywords(full_text),
                scientific_claims=claims,
            )
            articles.append(article)

        return articles

    def _fetch_stsci_news(self, limit: int) -> list[JWSTArticle]:
        """Fetch articles from Space Telescope Science Institute."""
        articles = []

        try:
            response = self.session.get(
                "https://webbtelescope.org/news/news-releases", timeout=30
            )
            soup = BeautifulSoup(response.text, "html.parser")

            # Find news article links
            news_items = soup.find_all("div", class_="news-listing-item")[:limit]

            for item in news_items:
                link_tag = item.find("a")
                if not link_tag:
                    continue

                url = "https://webbtelescope.org" + link_tag.get("href", "")
                title = link_tag.get_text(strip=True)

                # Fetch full article
                full_text = self._fetch_full_article(url)
                claims = self._extract_scientific_claims(full_text)

                article = JWSTArticle(
                    title=title,
                    summary=full_text[:500],
                    full_text=full_text,
                    source_url=url,
                    publication_date=str(datetime.now()),
                    image_urls=self._extract_images_from_url(url),
                    keywords=self._extract_keywords(full_text),
                    scientific_claims=claims,
                )
                articles.append(article)

        except Exception as e:
            print(f"STScI fetch error: {e}")

        return articles

    def _fetch_full_article(self, url: str) -> str:
        """Fetch and extract full text from an article URL."""
        try:
            response = self.session.get(url, timeout=30)
            soup = BeautifulSoup(response.text, "html.parser")

            # Remove script and style elements
            for element in soup(["script", "style", "nav", "footer", "header"]):
                element.decompose()

            # Try to find main content
            content = None
            for selector in [
                "article",
                ".post-content",
                ".entry-content",
                "main",
                ".content",
            ]:
                content = soup.select_one(selector)
                if content:
                    break

            if content:
                return content.get_text(separator=" ", strip=True)

            return soup.get_text(separator=" ", strip=True)[:5000]

        except Exception as e:
            print(f"Error fetching article {url}: {e}")
            return ""

    def _extract_images_from_url(self, url: str) -> list[str]:
        """Extract image URLs from an article page."""
        images = []
        try:
            response = self.session.get(url, timeout=30)
            soup = BeautifulSoup(response.text, "html.parser")

            for img in soup.find_all("img"):
                src = img.get("src") or img.get("data-src")
                if src and (
                    "webb" in src.lower()
                    or "jwst" in src.lower()
                    or "stsci" in src.lower()
                ):
                    if not src.startswith("http"):
                        src = "https://webbtelescope.org" + src
                    images.append(src)

        except Exception as e:
            print(f"Error extracting images: {e}")

        return images[:5]  # Limit to 5 images

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract scientific keywords from text."""
        keywords = []

        # Common JWST-related terms
        jwst_terms = [
            "exoplanet",
            "galaxy",
            "nebula",
            "star",
            "infrared",
            "spectrum",
            "atmosphere",
            "light-year",
            "redshift",
            "cosmic",
            "supernova",
            "black hole",
            "protostar",
            "stellar",
            "interstellar",
            "photon",
            "wavelength",
            "mirror",
            "NIRCam",
            "MIRI",
            "NIRSpec",
            "coronagraph",
        ]

        text_lower = text.lower()
        for term in jwst_terms:
            if term in text_lower:
                keywords.append(term)

        return keywords

    def _extract_scientific_claims(self, text: str) -> list[str]:
        """Extract scientific claims from article text."""
        claims = []

        # Patterns that indicate scientific claims
        claim_patterns = [
            r"discovered that [^.]+\.",
            r"found evidence [^.]+\.",
            r"reveals [^.]+\.",
            r"shows that [^.]+\.",
            r"detected [^.]+\.",
            r"observed [^.]+\.",
            r"measured [^.]+\.",
            r"confirmed [^.]+\.",
            r"\d+(?:\.\d+)? (?:light-years?|parsecs?|million|billion) [^.]+\.",
        ]

        for pattern in claim_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            claims.extend(matches[:2])  # Limit per pattern

        return claims[:10]  # Total limit

    def fetch_article_by_topic(self, topic: str) -> Optional[JWSTArticle]:
        """Fetch a specific article by topic search."""
        articles = self.fetch_latest_articles(limit=20)

        topic_lower = topic.lower()
        for article in articles:
            if (
                topic_lower in article.title.lower()
                or topic_lower in article.full_text.lower()
            ):
                return article

        return articles[0] if articles else None


# Demo/test data for when APIs are unavailable
def get_demo_article() -> JWSTArticle:
    """Return a demo article for testing."""
    return JWSTArticle(
        title="Webb Reveals Early Universe's Impossible Galaxies",
        summary="The James Webb Space Telescope has discovered galaxies in the early universe that appear impossibly massive for their age, challenging our understanding of cosmic evolution.",
        full_text="""
        The James Webb Space Telescope has made a groundbreaking discovery that is reshaping 
        our understanding of the early universe. Scientists have identified several galaxies 
        that existed just 500-700 million years after the Big Bang, yet appear to contain 
        as many stars as the modern Milky Way.
        
        These "impossible" galaxies challenge existing models of cosmic evolution, which 
        predicted that galaxies should have grown more slowly in the universe's infancy. 
        The discovery suggests that star formation in the early universe may have been 
        far more efficient than previously thought.
        
        Dr. Sarah Chen, lead researcher on the project, explains: "We're seeing galaxies 
        that shouldn't exist according to our models. They formed stars at rates we 
        thought were impossible." The galaxies were detected using Webb's NIRCam instrument, 
        which can see infrared light from the most distant objects in the universe.
        
        The light from these galaxies has traveled over 13 billion years to reach us, 
        meaning we see them as they were when the universe was less than 5% of its 
        current age. The infrared observations reveal details about the chemical 
        composition and star formation rates of these ancient stellar cities.
        
        This discovery opens new questions about dark matter's role in early galaxy 
        formation and may require revisions to the standard model of cosmology.
        """,
        source_url="https://webbtelescope.org/news/example",
        publication_date="2024-01-15",
        image_urls=["https://webbtelescope.org/images/example-galaxy.jpg"],
        keywords=[
            "galaxy",
            "early universe",
            "star formation",
            "infrared",
            "NIRCam",
            "cosmic",
        ],
        scientific_claims=[
            "Galaxies existed 500-700 million years after the Big Bang",
            "Early galaxies contain as many stars as the Milky Way",
            "Star formation was more efficient than models predicted",
            "Light traveled over 13 billion years to reach us",
        ],
    )
