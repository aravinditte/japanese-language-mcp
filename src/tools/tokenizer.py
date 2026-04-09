"""
Japanese tokenization and morphological analysis tools.
Uses fugashi (MeCab wrapper) for accurate Japanese NLP.
"""

from mcp.server.fastmcp import FastMCP
from typing import Optional

try:
    import fugashi
    FUGASHI_AVAILABLE = True
except ImportError:
    FUGASHI_AVAILABLE = False

try:
    import pykakasi
    KAKASI_AVAILABLE = True
except ImportError:
    KAKASI_AVAILABLE = False


def register_tokenizer_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def tokenize_japanese(text: str) -> dict:
        """
        Tokenize Japanese text into morphemes using MeCab.
        Returns each token with its surface form, reading, part-of-speech, and dictionary form.

        Args:
            text: Japanese text to tokenize (e.g., '日本語を勉強しています')
        """
        if not FUGASHI_AVAILABLE:
            return {
                "error": "fugashi is not installed. Run: pip install fugashi unidic-lite",
                "text": text
            }

        try:
            tagger = fugashi.Tagger()
            tokens = []
            for word in tagger(text):
                feature = word.feature
                tokens.append({
                    "surface": word.surface,
                    "reading": feature.kana if hasattr(feature, "kana") and feature.kana else word.surface,
                    "base_form": feature.lemma if hasattr(feature, "lemma") and feature.lemma else word.surface,
                    "part_of_speech": feature.pos1 if hasattr(feature, "pos1") else "unknown",
                    "pos_detail": feature.pos2 if hasattr(feature, "pos2") else "",
                    "conjugation_type": feature.cType if hasattr(feature, "cType") else "",
                    "conjugation_form": feature.cForm if hasattr(feature, "cForm") else "",
                })
            return {
                "text": text,
                "token_count": len(tokens),
                "tokens": tokens
            }
        except Exception as e:
            return {"error": str(e), "text": text}

    @mcp.tool()
    def to_romaji(text: str, output_mode: str = "hepburn") -> dict:
        """
        Convert Japanese text (kanji/kana) to Romaji (Roman alphabet).

        Args:
            text: Japanese text to convert (e.g., '東京は面白い')
            output_mode: Romanization system — 'hepburn' (default), 'kunrei', or 'passport'
        """
        if not KAKASI_AVAILABLE:
            return {
                "error": "pykakasi is not installed. Run: pip install pykakasi",
                "text": text
            }

        valid_modes = {"hepburn", "kunrei", "passport"}
        if output_mode not in valid_modes:
            output_mode = "hepburn"

        try:
            kks = pykakasi.kakasi()
            result = kks.convert(text)
            romaji_parts = []
            hiragana_parts = []
            katakana_parts = []
            for item in result:
                romaji_parts.append(item.get(output_mode, item.get("hepburn", item["orig"])))
                hiragana_parts.append(item.get("hira", item["orig"]))
                katakana_parts.append(item.get("kana", item["orig"]))

            return {
                "original": text,
                "romaji": " ".join(romaji_parts).strip(),
                "hiragana": "".join(hiragana_parts),
                "katakana": "".join(katakana_parts),
                "output_mode": output_mode,
                "segments": result
            }
        except Exception as e:
            return {"error": str(e), "text": text}

    @mcp.tool()
    def extract_kanji(text: str) -> dict:
        """
        Extract all unique kanji characters from a Japanese text, along with their positions.

        Args:
            text: Japanese text to extract kanji from (e.g., '私は日本語を勉強しています')
        """
        import unicodedata

        kanji_list = []
        seen = set()
        for i, char in enumerate(text):
            if "\u4e00" <= char <= "\u9fff" or "\u3400" <= char <= "\u4dbf":
                if char not in seen:
                    seen.add(char)
                    kanji_list.append({
                        "kanji": char,
                        "unicode": f"U+{ord(char):04X}",
                        "first_position": i,
                        "name": unicodedata.name(char, "unknown")
                    })

        return {
            "text": text,
            "unique_kanji_count": len(kanji_list),
            "kanji": kanji_list
        }

    @mcp.tool()
    def detect_script_types(text: str) -> dict:
        """
        Detect and count the types of scripts used in a Japanese text
        (Hiragana, Katakana, Kanji, Romaji/Latin, Numbers, Punctuation).

        Args:
            text: Any text to analyze for script composition
        """
        counts = {
            "hiragana": 0,
            "katakana": 0,
            "kanji": 0,
            "latin": 0,
            "digits": 0,
            "punctuation": 0,
            "other": 0
        }
        breakdown = []
        for char in text:
            cp = ord(char)
            if "\u3041" <= char <= "\u3096":
                counts["hiragana"] += 1
                script = "hiragana"
            elif "\u30a1" <= char <= "\u30f6":
                counts["katakana"] += 1
                script = "katakana"
            elif ("\u4e00" <= char <= "\u9fff") or ("\u3400" <= char <= "\u4dbf"):
                counts["kanji"] += 1
                script = "kanji"
            elif char.isascii() and char.isalpha():
                counts["latin"] += 1
                script = "latin"
            elif char.isdigit():
                counts["digits"] += 1
                script = "digits"
            elif not char.isalnum() and not char.isspace():
                counts["punctuation"] += 1
                script = "punctuation"
            else:
                counts["other"] += 1
                script = "other"
            breakdown.append({"char": char, "script": script})

        total = len(text)
        percentages = {k: round(v / total * 100, 1) if total else 0 for k, v in counts.items()}

        return {
            "text": text,
            "total_characters": total,
            "counts": counts,
            "percentages": percentages,
            "dominant_script": max(counts, key=counts.get) if total else "none"
        }
