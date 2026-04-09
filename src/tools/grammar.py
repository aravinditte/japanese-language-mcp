"""
Japanese grammar analysis and conjugation tools.
"""

from mcp.server.fastmcp import FastMCP
from typing import Optional

# Verb conjugation tables
GODAN_ENDINGS = {
    "u": {"masu": "います", "te": "って", "ta": "った", "nai": "わない", "ba": "えば", "potential": "える", "passive": "われる", "causative": "わせる"},
    "ku": {"masu": "きます", "te": "いて", "ta": "いた", "nai": "かない", "ba": "けば", "potential": "ける", "passive": "かれる", "causative": "かせる"},
    "gu": {"masu": "ぎます", "te": "いで", "ta": "いだ", "nai": "がない", "ba": "げば", "potential": "げる", "passive": "がれる", "causative": "がせる"},
    "su": {"masu": "します", "te": "して", "ta": "した", "nai": "さない", "ba": "せば", "potential": "せる", "passive": "される", "causative": "させる"},
    "tsu": {"masu": "ちます", "te": "って", "ta": "った", "nai": "たない", "ba": "てば", "potential": "てる", "passive": "たれる", "causative": "たせる"},
    "nu": {"masu": "にます", "te": "んで", "ta": "んだ", "nai": "なない", "ba": "ねば", "potential": "ねる", "passive": "なれる", "causative": "なせる"},
    "bu": {"masu": "びます", "te": "んで", "ta": "んだ", "nai": "ばない", "ba": "べば", "potential": "べる", "passive": "ばれる", "causative": "ばせる"},
    "mu": {"masu": "みます", "te": "んで", "ta": "んだ", "nai": "まない", "ba": "めば", "potential": "める", "passive": "まれる", "causative": "ませる"},
    "ru": {"masu": "ります", "te": "って", "ta": "った", "nai": "らない", "ba": "れば", "potential": "れる", "passive": "られる", "causative": "らせる"},
}

IRREGULAR_VERBS = {
    "する": {
        "dictionary": "する",
        "type": "irregular",
        "masu": "します",
        "te": "して",
        "ta": "した",
        "nai": "しない",
        "ba": "すれば",
        "potential": "できる",
        "passive": "される",
        "causative": "させる",
        "imperative": "しろ / せよ",
    },
    "くる": {
        "dictionary": "くる",
        "type": "irregular",
        "masu": "きます",
        "te": "きて",
        "ta": "きた",
        "nai": "こない",
        "ba": "くれば",
        "potential": "こられる",
        "passive": "こられる",
        "causative": "こさせる",
        "imperative": "こい",
    },
    "来る": {
        "dictionary": "来る",
        "type": "irregular",
        "masu": "来ます",
        "te": "来て",
        "ta": "来た",
        "nai": "来ない",
        "ba": "来れば",
        "potential": "来られる",
        "passive": "来られる",
        "causative": "来させる",
        "imperative": "来い",
    },
}

PARTICLES = {
    "は": {
        "romaji": "wa",
        "function": "Topic marker — marks the topic of the sentence (different from the grammatical subject)",
        "example": "私は学生です (Watashi wa gakusei desu) — As for me, I am a student",
        "jlpt": "N5"
    },
    "が": {
        "romaji": "ga",
        "function": "Subject marker — marks the grammatical subject or emphasizes the subject",
        "example": "猫が好きです (Neko ga suki desu) — I like cats",
        "jlpt": "N5"
    },
    "を": {
        "romaji": "wo/o",
        "function": "Object marker — marks the direct object of a transitive verb",
        "example": "本を読みます (Hon wo yomimasu) — I read a book",
        "jlpt": "N5"
    },
    "に": {
        "romaji": "ni",
        "function": "Direction/time/location marker — marks destination, time point, or indirect object",
        "example": "東京に行きます (Tōkyō ni ikimasu) — I go to Tokyo",
        "jlpt": "N5"
    },
    "で": {
        "romaji": "de",
        "function": "Location of action / means marker — where an action takes place or how it is done",
        "example": "電車で行きます (Densha de ikimasu) — I go by train",
        "jlpt": "N5"
    },
    "の": {
        "romaji": "no",
        "function": "Possessive / nominalizer — connects nouns, or turns a clause into a noun phrase",
        "example": "私の本 (Watashi no hon) — my book",
        "jlpt": "N5"
    },
    "と": {
        "romaji": "to",
        "function": "And / with — connects nouns (exhaustive list) or marks accompaniment",
        "example": "友達と行きます (Tomodachi to ikimasu) — I go with a friend",
        "jlpt": "N5"
    },
    "も": {
        "romaji": "mo",
        "function": "Also / too / either — replaces は or が to add inclusive meaning",
        "example": "私も学生です (Watashi mo gakusei desu) — I am also a student",
        "jlpt": "N5"
    },
    "か": {
        "romaji": "ka",
        "function": "Question marker — placed at the end of a sentence to form a question",
        "example": "学生ですか？ (Gakusei desu ka?) — Are you a student?",
        "jlpt": "N5"
    },
    "から": {
        "romaji": "kara",
        "function": "From / because — marks starting point (time/place) or reason",
        "example": "東京から来ました (Tōkyō kara kimashita) — I came from Tokyo",
        "jlpt": "N5"
    },
    "まで": {
        "romaji": "made",
        "function": "Until / up to — marks an endpoint in time or place",
        "example": "６時まで働きます (Roku-ji made hatarakimasu) — I work until 6 o'clock",
        "jlpt": "N5"
    },
    "より": {
        "romaji": "yori",
        "function": "Than / from — used in comparisons or to mark a starting point (more formal than から)",
        "example": "彼より背が高い (Kare yori se ga takai) — I am taller than him",
        "jlpt": "N4"
    },
    "ね": {
        "romaji": "ne",
        "function": "Sentence-final particle — seeks agreement, adds softness (similar to 'right?' or 'isn't it?')",
        "example": "いい天気ですね (Ii tenki desu ne) — Nice weather, isn't it?",
        "jlpt": "N5"
    },
    "よ": {
        "romaji": "yo",
        "function": "Sentence-final particle — conveys assertion, new information, or mild emphasis",
        "example": "これは本当ですよ (Kore wa hontō desu yo) — This is true, I tell you",
        "jlpt": "N5"
    },
}


def register_grammar_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def explain_particle(particle: str) -> dict:
        """
        Explain the grammatical function of a Japanese particle with examples.

        Args:
            particle: A Japanese particle to look up (e.g., 'は', 'が', 'を', 'に', 'で', 'の', 'と', 'も', 'か', 'から', 'まで', 'より', 'ね', 'よ')
        """
        if particle in PARTICLES:
            return {"particle": particle, **PARTICLES[particle]}
        return {
            "particle": particle,
            "message": f"No entry for '{particle}'. Supported particles: {', '.join(PARTICLES.keys())}"
        }

    @mcp.tool()
    def list_all_particles() -> dict:
        """
        List all supported Japanese particles with their romanization and JLPT level.
        """
        return {
            "count": len(PARTICLES),
            "particles": [
                {"particle": p, "romaji": v["romaji"], "jlpt": v["jlpt"], "short_function": v["function"].split("—")[0].strip()}
                for p, v in PARTICLES.items()
            ]
        }

    @mcp.tool()
    def conjugate_verb(verb: str, verb_type: str = "auto") -> dict:
        """
        Conjugate a Japanese verb into all major forms.

        Args:
            verb: Dictionary form of the verb in hiragana or kanji (e.g., 'たべる', '書く', 'する', '来る')
            verb_type: Verb type — 'godan', 'ichidan', 'irregular', or 'auto' for automatic detection
        """
        if verb in IRREGULAR_VERBS:
            entry = IRREGULAR_VERBS[verb]
            return {
                "verb": verb,
                "type": "irregular",
                "conjugations": {
                    "dictionary": verb,
                    "masu_form": entry.get("masu", ""),
                    "te_form": entry.get("te", ""),
                    "ta_form_past": entry.get("ta", ""),
                    "nai_form_negative": entry.get("nai", ""),
                    "ba_form_conditional": entry.get("ba", ""),
                    "potential": entry.get("potential", ""),
                    "passive": entry.get("passive", ""),
                    "causative": entry.get("causative", ""),
                    "imperative": entry.get("imperative", ""),
                }
            }

        # Ichidan (ru-verb) detection heuristic
        ichidan_endings = ["える", "ける", "げる", "せる", "てる", "ねる", "べる", "める", "れる",
                           "いる", "きる", "ぎる", "しる", "ちる", "にる", "ひる", "びる", "みる", "りる"]
        is_ichidan = verb_type == "ichidan" or (
            verb_type == "auto" and verb.endswith("る") and any(verb.endswith(e) for e in ichidan_endings)
        )

        if is_ichidan:
            stem = verb[:-1]
            return {
                "verb": verb,
                "type": "ichidan (ru-verb)",
                "conjugations": {
                    "dictionary": verb,
                    "masu_form": stem + "ます",
                    "te_form": stem + "て",
                    "ta_form_past": stem + "た",
                    "nai_form_negative": stem + "ない",
                    "ba_form_conditional": stem + "れば",
                    "potential": stem + "られる",
                    "passive": stem + "られる",
                    "causative": stem + "させる",
                    "imperative": stem + "ろ / " + stem + "よ",
                }
            }

        # Godan conjugation
        for ending, forms in GODAN_ENDINGS.items():
            hiragana_ending = {
                "u": "う", "ku": "く", "gu": "ぐ", "su": "す", "tsu": "つ",
                "nu": "ぬ", "bu": "ぶ", "mu": "む", "ru": "る"
            }.get(ending, "")
            if hiragana_ending and verb.endswith(hiragana_ending):
                stem = verb[:-1]
                vowel_stems = {
                    "u": "わ", "ku": "か", "gu": "が", "su": "さ", "tsu": "た",
                    "nu": "な", "bu": "ば", "mu": "ま", "ru": "ら"
                }
                return {
                    "verb": verb,
                    "type": f"godan ({ending}-verb)",
                    "conjugations": {
                        "dictionary": verb,
                        "masu_form": stem + forms["masu"],
                        "te_form": stem + forms["te"],
                        "ta_form_past": stem + forms["ta"],
                        "nai_form_negative": stem + forms["nai"],
                        "ba_form_conditional": stem + forms["ba"],
                        "potential": stem + forms["potential"],
                        "passive": stem + forms["passive"],
                        "causative": stem + forms["causative"],
                    }
                }

        return {
            "verb": verb,
            "error": "Could not determine verb type. Try specifying verb_type as 'godan', 'ichidan', or 'irregular'.",
            "supported_irregular_verbs": list(IRREGULAR_VERBS.keys())
        }

    @mcp.tool()
    def explain_grammar_pattern(pattern: str) -> dict:
        """
        Explain a Japanese grammar pattern or expression.

        Args:
            pattern: A grammar pattern to explain (e.g., 'て+いる', 'たい', 'なければならない', 'ながら', 'ので', 'のに', 'ば', 'たら', 'と', 'なら', 'けど', 'し', 'から')
        """
        GRAMMAR_PATTERNS = {
            "て+いる": {
                "pattern": "Verb (て-form) + いる",
                "meaning": "Expresses an ongoing action (present progressive) or a resulting state",
                "examples": [
                    {"japanese": "食べている", "romaji": "tabete iru", "english": "is eating (ongoing action)"},
                    {"japanese": "結婚している", "romaji": "kekkon shite iru", "english": "is married (resulting state)"},
                ],
                "jlpt": "N5",
                "notes": "The nuance depends on the verb: action verbs → progressive; change-of-state verbs → resulting state"
            },
            "たい": {
                "pattern": "Verb (stem) + たい",
                "meaning": "Expresses the speaker's desire to do something ('want to')",
                "examples": [
                    {"japanese": "食べたい", "romaji": "tabetai", "english": "want to eat"},
                    {"japanese": "日本に行きたい", "romaji": "Nihon ni ikitai", "english": "want to go to Japan"},
                ],
                "jlpt": "N5",
                "notes": "Cannot be used for a third person's desires directly — use たがっている for that"
            },
            "なければならない": {
                "pattern": "Verb (negative stem) + なければならない",
                "meaning": "Expresses obligation or necessity ('must', 'have to')",
                "examples": [
                    {"japanese": "勉強しなければならない", "romaji": "benkyō shinakereba naranai", "english": "must study"},
                    {"japanese": "行かなければならない", "romaji": "ikanakereba naranai", "english": "have to go"},
                ],
                "jlpt": "N4",
                "notes": "Colloquially shortened to なきゃ or なくちゃ"
            },
            "ながら": {
                "pattern": "Verb (stem) + ながら",
                "meaning": "Expresses doing two actions simultaneously ('while doing')",
                "examples": [
                    {"japanese": "音楽を聞きながら勉強する", "romaji": "ongaku wo kikinagara benkyō suru", "english": "study while listening to music"},
                ],
                "jlpt": "N4",
                "notes": "Both actions must have the same subject; the main action comes at the end"
            },
            "ので": {
                "pattern": "Clause + ので + result",
                "meaning": "Expresses reason or cause — more polite and objective than から",
                "examples": [
                    {"japanese": "雨が降っているので、傘を持って行く", "romaji": "ame ga futte iru node, kasa wo motte iku", "english": "Because it's raining, I'll take an umbrella"},
                ],
                "jlpt": "N4",
                "notes": "Preferred in formal/polite contexts over から"
            },
            "ば": {
                "pattern": "Verb (ば-form) + result",
                "meaning": "Conditional form — 'if (condition), then (result)'",
                "examples": [
                    {"japanese": "食べれば元気になる", "romaji": "tabereba genki ni naru", "english": "If you eat, you'll feel better"},
                    {"japanese": "安ければ買う", "romaji": "yasukereba kau", "english": "If it's cheap, I'll buy it"},
                ],
                "jlpt": "N4",
                "notes": "The result clause cannot be a command or volitional form"
            },
            "たら": {
                "pattern": "Verb (た-form) + ら",
                "meaning": "Conditional — 'when', 'if', or 'after' — focuses on a completed condition",
                "examples": [
                    {"japanese": "家に帰ったら電話して", "romaji": "ie ni kaettara denwa shite", "english": "When you get home, call me"},
                    {"japanese": "もし時間があったら行く", "romaji": "moshi jikan ga attara iku", "english": "If I have time, I'll go"},
                ],
                "jlpt": "N4",
                "notes": "More flexible than ば — result clause can be commands, requests, or past events"
            },
            "のに": {
                "pattern": "Clause + のに",
                "meaning": "Expresses contrast, disappointment, or unexpectedness ('even though', 'despite')",
                "examples": [
                    {"japanese": "一生懸命勉強したのに、試験に落ちた", "romaji": "isshōkenmei benkyō shita noni, shiken ni ochita", "english": "Even though I studied hard, I failed the exam"},
                ],
                "jlpt": "N3",
                "notes": "Different from ので — のに implies the result was contrary to expectation or speaker's wish"
            },
            "し": {
                "pattern": "Clause1 + し、Clause2 + し (、...) + main clause",
                "meaning": "Lists multiple reasons or characteristics ('and', 'also', 'besides')",
                "examples": [
                    {"japanese": "安いし、おいしいし、このレストランが好きだ", "romaji": "yasui shi, oishii shi, kono resutoran ga suki da", "english": "This restaurant is cheap, delicious — I like it"},
                ],
                "jlpt": "N3",
                "notes": "Implies non-exhaustive listing — there may be more reasons not mentioned"
            },
            "から": {
                "pattern": "Clause + から + result",
                "meaning": "Expresses subjective reason — 'because', 'so'",
                "examples": [
                    {"japanese": "疲れたから、休む", "romaji": "tsukareta kara, yasumu", "english": "Because I'm tired, I'll rest"},
                ],
                "jlpt": "N5",
                "notes": "More subjective and casual than ので; can be used for commands/requests"
            },
            "けど": {
                "pattern": "Clause + けど / けれど(も)",
                "meaning": "Expresses contrast or concession ('but', 'although', 'however')",
                "examples": [
                    {"japanese": "高いけど、買う", "romaji": "takai kedo, kau", "english": "It's expensive, but I'll buy it"},
                ],
                "jlpt": "N5",
                "notes": "けど is casual; けれど and けれども are more formal. Often used to soften a statement"
            },
            "なら": {
                "pattern": "Noun/Clause + なら",
                "meaning": "Conditional — 'if that is the case', 'speaking of', 'if you mean'",
                "examples": [
                    {"japanese": "日本語を勉強するなら、ひらがなから始めよう", "romaji": "Nihongo wo benkyō suru nara, hiragana kara hajimeyō", "english": "If you're going to study Japanese, start with hiragana"},
                ],
                "jlpt": "N4",
                "notes": "なら assumes the condition is already true or given — based on information from context"
            },
        }

        # Normalize key for lookup
        normalized = pattern.strip()
        if normalized in GRAMMAR_PATTERNS:
            return {"lookup": normalized, **GRAMMAR_PATTERNS[normalized]}

        # Fuzzy match
        matches = [k for k in GRAMMAR_PATTERNS if normalized in k or k in normalized]
        if matches:
            return {
                "lookup": normalized,
                "closest_match": matches[0],
                **GRAMMAR_PATTERNS[matches[0]]
            }

        return {
            "pattern": normalized,
            "message": "Pattern not found in database.",
            "available_patterns": list(GRAMMAR_PATTERNS.keys())
        }
