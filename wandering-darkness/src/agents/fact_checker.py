"""Cross-checking agent for verifying scientific claims."""

import google.generativeai as genai
from typing import Optional
import os
import json
import re

from models.schemas import JWSTArticle, FactCheckResult


class FactChecker:
    """
    Cross-checks scientific claims against source content.
    Uses Gemini for semantic analysis and verification.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel("gemini-1.5-flash")
        else:
            self.model = None
            print("Warning: No API key provided. Using basic fact checking.")

    def cross_check_article(self, article: JWSTArticle) -> list[FactCheckResult]:
        """
        Cross-check all claims in an article against its source content.
        """
        results = []

        for claim in article.scientific_claims:
            result = self._verify_claim(claim, article.full_text, article.source_url)
            results.append(result)

        return results

    def _verify_claim(
        self, claim: str, source_text: str, source_url: str
    ) -> FactCheckResult:
        """Verify a single claim against source text."""

        if self.model:
            return self._verify_with_gemini(claim, source_text, source_url)
        else:
            return self._verify_basic(claim, source_text, source_url)

    def _verify_with_gemini(
        self, claim: str, source_text: str, source_url: str
    ) -> FactCheckResult:
        """Use Gemini to verify claim against source."""

        prompt = f"""You are a scientific fact-checker. Analyze whether the following claim 
is supported by the source text provided.

CLAIM: {claim}

SOURCE TEXT:
{source_text[:3000]}

Respond in JSON format:
{{
    "verified": true/false,
    "confidence": 0.0-1.0,
    "explanation": "Brief explanation of verification",
    "supporting_evidence": "Quote from source if verified, or 'No direct support' if not"
}}

Only respond with the JSON, no other text."""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Extract JSON from response
            json_match = re.search(r"\{[^{}]*\}", response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())

                return FactCheckResult(
                    claim=claim,
                    verified=result.get("verified", False),
                    confidence=float(result.get("confidence", 0.5)),
                    source_reference=source_url,
                    explanation=result.get("explanation", "Unable to verify"),
                )
        except Exception as e:
            print(f"Gemini verification error: {e}")

        # Fallback to basic verification
        return self._verify_basic(claim, source_text, source_url)

    def _verify_basic(
        self, claim: str, source_text: str, source_url: str
    ) -> FactCheckResult:
        """Basic keyword-based verification without AI."""

        claim_lower = claim.lower()
        source_lower = source_text.lower()

        # Extract key terms from claim
        key_terms = [
            word for word in claim_lower.split() if len(word) > 4 and word.isalpha()
        ]

        # Count how many key terms appear in source
        matches = sum(1 for term in key_terms if term in source_lower)
        match_ratio = matches / len(key_terms) if key_terms else 0

        # Check for numbers in claim and verify they appear in source
        numbers = re.findall(r"\d+(?:\.\d+)?", claim)
        number_matches = sum(1 for num in numbers if num in source_text)
        number_ratio = number_matches / len(numbers) if numbers else 1.0

        # Calculate confidence
        confidence = match_ratio * 0.6 + number_ratio * 0.4
        verified = confidence > 0.5

        return FactCheckResult(
            claim=claim,
            verified=verified,
            confidence=round(confidence, 2),
            source_reference=source_url,
            explanation=f"Basic verification: {matches}/{len(key_terms)} key terms found in source",
        )

    def generate_verification_report(self, results: list[FactCheckResult]) -> str:
        """Generate a summary report of fact-checking results."""

        total = len(results)
        verified = sum(1 for r in results if r.verified)
        avg_confidence = sum(r.confidence for r in results) / total if total > 0 else 0

        # Format the confidence as percentage string first, then pad it
        confidence_str = f"{avg_confidence:.1%}"

        report = f"""
    ╔══════════════════════════════════════════════════════════════╗
    ║                   FACT CHECK REPORT                          ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  Total Claims Analyzed: {total:<36}║
    ║  Verified Claims: {verified:<42}║
    ║  Average Confidence: {confidence_str:<39}║
    ╠══════════════════════════════════════════════════════════════╣
    ║  DETAILED RESULTS:                                           ║
    ╚══════════════════════════════════════════════════════════════╝
    """

        for i, result in enumerate(results, 1):
            status = "✓ VERIFIED" if result.verified else "✗ UNVERIFIED"
            claim_display = (
                result.claim[:70] + "..." if len(result.claim) > 70 else result.claim
            )
            report += f"""
    [{i}] {status} (Confidence: {result.confidence:.0%})
        Claim: {claim_display}
        Note: {result.explanation}
    """

        return report

        return report
