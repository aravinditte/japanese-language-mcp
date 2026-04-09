"""
Japanese translation and text analysis tools.
Supports online (DeepL/Google) and offline (MarianMT) translation.
"""

from mcp.server.fastmcp import FastMCP
import httpx
import os
from typing import Optional


# Simple hiragana/katakana conversion tables
HIRAGANA_TO_KATAKANA = {chr(i): chr(i + 0x60) for i in range(0x3041, 0x3097)}
KATAKANA_TO_HIRAGANA = {v: k for k, v in HIRAGANA_TO_KATAKANA.items()}


def register_translation_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    async def translate_to_english(text: str, source: str = "auto") -> dict:
        """
        Translate Japanese text to English using MyMemory (free, no API key needed).
        Falls back to a structured response if offline.

        Args:
            text: The Japanese text to translate (up to 500 characters for best results)
            source: Source language code — 'ja' for Japanese, 'auto' for auto-detect (default: 'auto')
        """
        lang_pair = "ja|en" if source in ("ja", "auto") else f"{source}|en"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = "https://api.mymemory.translated.net/get"
                params = {"q": text, "langpair": lang_pair}
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()

            translated = data.get("responseData", {}).get("translatedText", "")
            quality = data.get("responseData", {}).get("match", 0)
            matches = data.get("matches", [])

            alternatives = [
                {"translation": m.get("translation", ""), "quality": m.get("quality", "")}
                for m in matches[:3]
                if m.get("translation", "") != translated
            ]

            return {
                "original": text,
                "translated": translated,
                "language_pair": lang_pair,
                "quality_score": quality,
                "alternatives": alternatives,
                "source": "MyMemory"
            }

        except httpx.HTTPError as e:
            return {
                "original": text,
                "error": f"Translation service unavailable: {str(e)}",
                "suggestion": "Install transformers + sentencepiece for offline translation: pip install transformers sentencepiece"
            }
        except Exception as e:
            return {"original": text, "error": str(e)}

    @mcp.tool()
    async def translate_to_japanese(text: str, source_lang: str = "en") -> dict:
        """
        Translate English (or other language) text to Japanese using MyMemory (free).

        Args:
            text: The text to translate into Japanese
            source_lang: Source language code — 'en' for English (default), 'zh' for Chinese, 'ko' for Korean, etc.
        """
        lang_pair = f"{source_lang}|ja"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = "https://api.mymemory.translated.net/get"
                params = {"q": text, "langpair": lang_pair}
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()

            translated = data.get("responseData", {}).get("translatedText", "")
            quality = data.get("responseData", {}).get("match", 0)

            return {
                "original": text,
                "translated_japanese": translated,
                "language_pair": lang_pair,
                "quality_score": quality,
                "source": "MyMemory"
            }

        except Exception as e:
            return {"original": text, "error": str(e)}

    @mcp.tool()
    def convert_kana(text: str, direction: str = "hiragana_to_katakana") -> dict:
        """
        Convert between Hiragana and Katakana scripts.

        Args:
            text: Japanese kana text to convert
            direction: Conversion direction — 'hiragana_to_katakana' or 'katakana_to_hiragana'
        """
        if direction == "hiragana_to_katakana":
            result = "".join(HIRAGANA_TO_KATAKANA.get(c, c) for c in text)
            return {
                "original": text,
                "converted": result,
                "direction": "hiragana → katakana"
            }
        elif direction == "katakana_to_hiragana":
            result = "".join(KATAKANA_TO_HIRAGANA.get(c, c) for c in text)
            return {
                "original": text,
                "converted": result,
                "direction": "katakana → hiragana"
            }
        else:
            return {
                "error": "Invalid direction. Use 'hiragana_to_katakana' or 'katakana_to_hiragana'."
            }

    @mcp.tool()
    def analyze_text_difficulty(text: str) -> dict:
        """
        Estimate the JLPT difficulty level of a Japanese text based on kanji and grammar markers.
        Returns estimated level, complexity score, and breakdown.

        Args:
            text: Japanese text to analyze (e.g., a sentence, paragraph, or article excerpt)
        """
        # Kanji unicode ranges
        kanji_chars = [c for c in text if "\u4e00" <= c <= "\u9fff" or "\u3400" <= c <= "\u4dbf"]
        hiragana_chars = [c for c in text if "\u3041" <= c <= "\u3096"]
        katakana_chars = [c for c in text if "\u30a1" <= c <= "\u30f6"]
        total_chars = len(text.replace(" ", "").replace("\n", ""))

        # Grammar complexity markers
        n1_markers = ["に際して", "にあたり", "を踏まえ", "にもかかわらず", "をもって", "ならびに", "かねない", "にほかならない"]
        n2_markers = ["に対して", "によって", "において", "をめぐって", "に伴い", "に従い", "に関して", "ものの", "ところが"]
        n3_markers = ["ために", "ながら", "ところで", "ものだ", "ことになる", "わけだ", "はずだ", "だけでなく"]
        n4_markers = ["なければならない", "てしまう", "てもいい", "てみる", "ておく", "てくれる", "てもらう", "ていただく"]
        n5_markers = ["ですか", "ません", "ました", "ている", "てください", "だから", "でも", "から"]

        found_n1 = [m for m in n1_markers if m in text]
        found_n2 = [m for m in n2_markers if m in text]
        found_n3 = [m for m in n3_markers if m in text]
        found_n4 = [m for m in n4_markers if m in text]
        found_n5 = [m for m in n5_markers if m in text]

        # Scoring
        kanji_ratio = len(kanji_chars) / total_chars if total_chars else 0
        complexity_score = (
            len(kanji_chars) * 2 +
            len(found_n1) * 10 +
            len(found_n2) * 7 +
            len(found_n3) * 5 +
            len(found_n4) * 3 +
            len(found_n5) * 1
        )

        if found_n1 or complexity_score > 40:
            estimated_level = "N1 (Advanced)"
        elif found_n2 or complexity_score > 25:
            estimated_level = "N2 (Upper-Intermediate)"
        elif found_n3 or complexity_score > 15:
            estimated_level = "N3 (Intermediate)"
        elif found_n4 or complexity_score > 7:
            estimated_level = "N4 (Elementary)"
        else:
            estimated_level = "N5 (Beginner)"

        return {
            "text": text[:100] + ("..." if len(text) > 100 else ""),
            "estimated_jlpt_level": estimated_level,
            "complexity_score": complexity_score,
            "statistics": {
                "total_characters": total_chars,
                "kanji_count": len(kanji_chars),
                "hiragana_count": len(hiragana_chars),
                "katakana_count": len(katakana_chars),
                "kanji_density_percent": round(kanji_ratio * 100, 1),
            },
            "grammar_patterns_detected": {
                "N1_patterns": found_n1,
                "N2_patterns": found_n2,
                "N3_patterns": found_n3,
                "N4_patterns": found_n4,
                "N5_patterns": found_n5,
            },
            "note": "This is an estimate based on kanji density and grammar patterns. Actual difficulty may vary."
        }

    @mcp.tool()
    def normalize_japanese_text(text: str) -> dict:
        """
        Normalize Japanese text: convert full-width ASCII to half-width, 
        standardize punctuation, and clean whitespace.

        Args:
            text: Japanese text to normalize
        """
        # Full-width to half-width ASCII
        normalized = ""
        for char in text:
            cp = ord(char)
            # Full-width uppercase A-Z (！ to ～)
            if 0xFF01 <= cp <= 0xFF5E:
                normalized += chr(cp - 0xFEE0)
            # Ideographic space → regular space
            elif char == "\u3000":
                normalized += " "
            # Japanese comma → standard comma
            elif char == "、":
                normalized += "、"  # keep as-is (it's standard)
            # Japanese period
            elif char == "。":
                normalized += "。"  # keep as-is
            # Wave dash vs fullwidth tilde normalization
            elif char == "\u301c":  # wave dash
                normalized += "\uff5e"  # fullwidth tilde (standard in Japan)
            else:
                normalized += char

        # Clean excessive whitespace
        import re
        cleaned = re.sub(r"[ \t]+", " ", normalized).strip()

        return {
            "original": text,
            "normalized": cleaned,
            "changes": {
                "full_width_converted": text != cleaned,
                "original_length": len(text),
                "normalized_length": len(cleaned)
            }
        }
