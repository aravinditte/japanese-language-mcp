"""
Japanese dictionary lookup tools using JMdict (via jisho.org API) and local JLPT word lists.
"""

from mcp.server.fastmcp import FastMCP
import httpx
import json
from typing import Optional


JLPT_VOCABULARY = {
    "N5": [
        {"word": "私", "reading": "わたし", "meaning": "I, me", "pos": "pronoun"},
        {"word": "日本語", "reading": "にほんご", "meaning": "Japanese language", "pos": "noun"},
        {"word": "学校", "reading": "がっこう", "meaning": "school", "pos": "noun"},
        {"word": "先生", "reading": "せんせい", "meaning": "teacher", "pos": "noun"},
        {"word": "食べる", "reading": "たべる", "meaning": "to eat", "pos": "verb (ichidan)"},
        {"word": "飲む", "reading": "のむ", "meaning": "to drink", "pos": "verb (godan)"},
        {"word": "見る", "reading": "みる", "meaning": "to see, to look, to watch", "pos": "verb (ichidan)"},
        {"word": "行く", "reading": "いく", "meaning": "to go", "pos": "verb (godan)"},
        {"word": "来る", "reading": "くる", "meaning": "to come", "pos": "verb (irregular)"},
        {"word": "する", "reading": "する", "meaning": "to do", "pos": "verb (irregular)"},
        {"word": "大きい", "reading": "おおきい", "meaning": "big, large", "pos": "i-adjective"},
        {"word": "小さい", "reading": "ちいさい", "meaning": "small, little", "pos": "i-adjective"},
        {"word": "新しい", "reading": "あたらしい", "meaning": "new", "pos": "i-adjective"},
        {"word": "古い", "reading": "ふるい", "meaning": "old (not for people)", "pos": "i-adjective"},
        {"word": "時間", "reading": "じかん", "meaning": "time", "pos": "noun"},
        {"word": "今日", "reading": "きょう", "meaning": "today", "pos": "noun"},
        {"word": "明日", "reading": "あした", "meaning": "tomorrow", "pos": "noun"},
        {"word": "昨日", "reading": "きのう", "meaning": "yesterday", "pos": "noun"},
        {"word": "友達", "reading": "ともだち", "meaning": "friend", "pos": "noun"},
        {"word": "家", "reading": "いえ / うち", "meaning": "house, home", "pos": "noun"},
    ],
    "N4": [
        {"word": "経験", "reading": "けいけん", "meaning": "experience", "pos": "noun / suru-verb"},
        {"word": "練習", "reading": "れんしゅう", "meaning": "practice, training", "pos": "noun / suru-verb"},
        {"word": "意味", "reading": "いみ", "meaning": "meaning, significance", "pos": "noun"},
        {"word": "説明", "reading": "せつめい", "meaning": "explanation", "pos": "noun / suru-verb"},
        {"word": "準備", "reading": "じゅんび", "meaning": "preparation, arrangement", "pos": "noun / suru-verb"},
        {"word": "計画", "reading": "けいかく", "meaning": "plan, project", "pos": "noun / suru-verb"},
        {"word": "決める", "reading": "きめる", "meaning": "to decide", "pos": "verb (ichidan)"},
        {"word": "覚える", "reading": "おぼえる", "meaning": "to remember, to memorize", "pos": "verb (ichidan)"},
        {"word": "忘れる", "reading": "わすれる", "meaning": "to forget", "pos": "verb (ichidan)"},
        {"word": "集める", "reading": "あつめる", "meaning": "to collect, to gather", "pos": "verb (ichidan)"},
        {"word": "親切", "reading": "しんせつ", "meaning": "kindness, kind", "pos": "na-adjective / noun"},
        {"word": "丁寧", "reading": "ていねい", "meaning": "polite, careful", "pos": "na-adjective"},
        {"word": "大切", "reading": "たいせつ", "meaning": "important, precious", "pos": "na-adjective"},
        {"word": "必要", "reading": "ひつよう", "meaning": "necessary, essential", "pos": "na-adjective / noun"},
    ],
    "N3": [
        {"word": "影響", "reading": "えいきょう", "meaning": "influence, effect, impact", "pos": "noun / suru-verb"},
        {"word": "状況", "reading": "じょうきょう", "meaning": "situation, circumstances", "pos": "noun"},
        {"word": "判断", "reading": "はんだん", "meaning": "judgment, decision", "pos": "noun / suru-verb"},
        {"word": "確認", "reading": "かくにん", "meaning": "confirmation, verification", "pos": "noun / suru-verb"},
        {"word": "対応", "reading": "たいおう", "meaning": "correspondence, dealing with", "pos": "noun / suru-verb"},
        {"word": "問題", "reading": "もんだい", "meaning": "problem, question, issue", "pos": "noun"},
        {"word": "解決", "reading": "かいけつ", "meaning": "solution, resolution", "pos": "noun / suru-verb"},
        {"word": "提案", "reading": "ていあん", "meaning": "proposal, suggestion", "pos": "noun / suru-verb"},
        {"word": "様子", "reading": "ようす", "meaning": "state, condition, appearance", "pos": "noun"},
        {"word": "理由", "reading": "りゆう", "meaning": "reason, motive", "pos": "noun"},
    ],
    "N2": [
        {"word": "把握", "reading": "はあく", "meaning": "grasp, comprehension, understanding", "pos": "noun / suru-verb"},
        {"word": "実施", "reading": "じっし", "meaning": "implementation, enforcement", "pos": "noun / suru-verb"},
        {"word": "促進", "reading": "そくしん", "meaning": "promotion, acceleration", "pos": "noun / suru-verb"},
        {"word": "維持", "reading": "いじ", "meaning": "maintenance, preservation", "pos": "noun / suru-verb"},
        {"word": "展開", "reading": "てんかい", "meaning": "development, deployment, expansion", "pos": "noun / suru-verb"},
        {"word": "概念", "reading": "がいねん", "meaning": "concept, notion", "pos": "noun"},
        {"word": "前提", "reading": "ぜんてい", "meaning": "premise, precondition", "pos": "noun"},
        {"word": "一方", "reading": "いっぽう", "meaning": "on the other hand; meanwhile", "pos": "noun / conjunction"},
    ],
    "N1": [
        {"word": "醸成", "reading": "じょうせい", "meaning": "cultivation (of atmosphere), brewing", "pos": "noun / suru-verb"},
        {"word": "逡巡", "reading": "しゅんじゅん", "meaning": "hesitation, vacillation", "pos": "noun / suru-verb"},
        {"word": "俯瞰", "reading": "ふかん", "meaning": "bird's-eye view, overview", "pos": "noun / suru-verb"},
        {"word": "齟齬", "reading": "そご", "meaning": "discrepancy, inconsistency", "pos": "noun"},
        {"word": "顕在化", "reading": "けんざいか", "meaning": "materialization, manifestation", "pos": "noun / suru-verb"},
        {"word": "敷衍", "reading": "ふえん", "meaning": "elaboration, exposition", "pos": "noun / suru-verb"},
    ]
}


def register_dictionary_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    async def lookup_word(word: str, include_examples: bool = True) -> dict:
        """
        Look up a Japanese word using the Jisho.org API (online).
        Returns readings, meanings, parts of speech, JLPT level, and example sentences.

        Args:
            word: Word to look up — can be kanji, kana, or romaji (e.g., '勉強', 'べんきょう', 'study')
            include_examples: Whether to include example sentences (default: True)
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = f"https://jisho.org/api/v1/search/words?keyword={word}"
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()

            results = data.get("data", [])
            if not results:
                return {"word": word, "found": False, "message": "No results found on Jisho."}

            output = []
            for entry in results[:3]:
                slug = entry.get("slug", "")
                jlpt = entry.get("jlpt", [])
                is_common = entry.get("is_common", False)

                japanese = entry.get("japanese", [])
                readings = [
                    {"word": j.get("word", ""), "reading": j.get("reading", "")}
                    for j in japanese
                ]

                senses = entry.get("senses", [])
                meanings = []
                for sense in senses[:5]:
                    meanings.append({
                        "english": sense.get("english_definitions", []),
                        "parts_of_speech": sense.get("parts_of_speech", []),
                        "tags": sense.get("tags", []),
                        "restrictions": sense.get("restrictions", []),
                        "info": sense.get("info", []),
                    })

                result = {
                    "slug": slug,
                    "is_common": is_common,
                    "jlpt": jlpt,
                    "readings": readings,
                    "meanings": meanings,
                    "jisho_url": f"https://jisho.org/word/{slug}"
                }
                output.append(result)

            return {"word": word, "found": True, "results": output}

        except httpx.HTTPError as e:
            return {"word": word, "error": f"HTTP error: {str(e)}"}
        except Exception as e:
            return {"word": word, "error": str(e)}

    @mcp.tool()
    def get_jlpt_vocabulary(level: str, limit: int = 20) -> dict:
        """
        Get vocabulary words for a specific JLPT level from the built-in word list.

        Args:
            level: JLPT level — 'N5', 'N4', 'N3', 'N2', or 'N1' (N5 is easiest, N1 is hardest)
            limit: Maximum number of words to return (default: 20, max: 50)
        """
        level = level.upper().strip()
        if level not in JLPT_VOCABULARY:
            return {
                "error": f"Invalid JLPT level '{level}'.",
                "valid_levels": list(JLPT_VOCABULARY.keys())
            }

        words = JLPT_VOCABULARY[level]
        limit = max(1, min(limit, 50))
        return {
            "level": level,
            "total_available": len(words),
            "returned": min(len(words), limit),
            "words": words[:limit]
        }

    @mcp.tool()
    async def search_kanji(kanji: str) -> dict:
        """
        Look up a single kanji character: readings, meanings, stroke count, JLPT level, grade.
        Uses the KanjiAlive API (free, no key required).

        Args:
            kanji: A single kanji character to look up (e.g., '日', '語', '食')
        """
        if len(kanji) != 1:
            return {"error": "Please provide exactly one kanji character."}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = f"https://kanjialive.com/api/public/kanji/{kanji}"
                resp = await client.get(url)
                if resp.status_code == 404:
                    # Try Jisho kanji search as fallback
                    jisho_url = f"https://jisho.org/api/v1/search/words?keyword={kanji} #kanji"
                    resp2 = await client.get(jisho_url)
                    data = resp2.json()
                    return {
                        "kanji": kanji,
                        "source": "jisho_fallback",
                        "data": data.get("data", [])[:3]
                    }
                resp.raise_for_status()
                data = resp.json()

            ka = data.get("ka_detail", {}) or {}
            ex = data.get("examples", []) or []

            return {
                "kanji": kanji,
                "meanings": data.get("meaning", ""),
                "on_readings": data.get("on", ""),
                "kun_readings": data.get("kun", ""),
                "jlpt_level": data.get("jlpt", ""),
                "grade": data.get("grade", ""),
                "stroke_count": ka.get("stroke_count", ""),
                "radical": ka.get("rad", {}).get("character", ""),
                "examples": [
                    {
                        "japanese": ex_item.get("japanese", ""),
                        "meaning": ex_item.get("meaning", {}).get("english", "")
                    }
                    for ex_item in ex[:5]
                ],
                "source": "kanjialive"
            }

        except Exception as e:
            return {"kanji": kanji, "error": str(e)}

    @mcp.tool()
    def generate_flashcards(level: str, count: int = 5) -> dict:
        """
        Generate JLPT vocabulary flashcards for study practice.
        Each card shows the word, reading, meaning, and a usage hint.

        Args:
            level: JLPT level — 'N5', 'N4', 'N3', 'N2', or 'N1'
            count: Number of flashcards to generate (default: 5, max: 15)
        """
        import random

        level = level.upper().strip()
        if level not in JLPT_VOCABULARY:
            return {
                "error": f"Invalid JLPT level '{level}'.",
                "valid_levels": list(JLPT_VOCABULARY.keys())
            }

        words = JLPT_VOCABULARY[level]
        count = max(1, min(count, 15))
        selected = random.sample(words, min(count, len(words)))

        flashcards = []
        for i, word in enumerate(selected, 1):
            flashcards.append({
                "card": i,
                "front": {
                    "word": word["word"],
                    "hint": f"Part of speech: {word['pos']}"
                },
                "back": {
                    "reading": word["reading"],
                    "meaning": word["meaning"],
                    "pos": word["pos"],
                    "jlpt": level
                }
            })

        return {
            "level": level,
            "flashcard_count": len(flashcards),
            "flashcards": flashcards,
            "study_tip": f"Try to recall the reading and meaning before flipping to the back. These are {level} level words."
        }
