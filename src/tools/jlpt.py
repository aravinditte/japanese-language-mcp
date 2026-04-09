"""
JLPT (Japanese Language Proficiency Test) study tools.
Quiz generation, level assessment, and study planning.
"""

from mcp.server.fastmcp import FastMCP
import random
from typing import Optional


QUIZ_BANK = {
    "N5": [
        {
            "question": "What is the reading of 日本語?",
            "options": ["にほんご", "にほんぐ", "にっぽんご", "にっぽんぐ"],
            "answer": "にほんご",
            "explanation": "日本語 (Nihongo) means 'Japanese language'. 日 = ni, 本 = hon, 語 = go."
        },
        {
            "question": "Which particle marks the direct object of a verb?",
            "options": ["は", "が", "を", "に"],
            "answer": "を",
            "explanation": "を (wo/o) is the object marker. Example: 本を読む (hon wo yomu) = read a book."
        },
        {
            "question": "What does 食べる (たべる) mean?",
            "options": ["to drink", "to eat", "to sleep", "to read"],
            "answer": "to eat",
            "explanation": "食べる (taberu) is an ichidan verb meaning 'to eat'. Its masu form is 食べます."
        },
        {
            "question": "Which of these is the correct way to say 'I am a student'?",
            "options": ["私は学生です", "私が学生を", "私に学生は", "私で学生です"],
            "answer": "私は学生です",
            "explanation": "私は学生です (Watashi wa gakusei desu). は marks the topic, です is the copula."
        },
        {
            "question": "What does 大きい (おおきい) mean?",
            "options": ["small", "hot", "big", "fast"],
            "answer": "big",
            "explanation": "大きい (ookii) is an i-adjective meaning 'big' or 'large'. Opposite: 小さい (chiisai)."
        },
    ],
    "N4": [
        {
            "question": "Which grammar pattern expresses 'want to do'?",
            "options": ["〜てもいい", "〜たい", "〜なければならない", "〜てしまう"],
            "answer": "〜たい",
            "explanation": "〜たい is attached to the verb stem to express desire. E.g., 食べたい = want to eat."
        },
        {
            "question": "What is the て-form of 書く (かく)?",
            "options": ["書いて", "書って", "書けて", "書かて"],
            "answer": "書いて",
            "explanation": "く-ending godan verbs have て-form いて. 書く → 書いて (kaite)."
        },
        {
            "question": "What does なければならない express?",
            "options": ["permission", "ability", "obligation/necessity", "desire"],
            "answer": "obligation/necessity",
            "explanation": "〜なければならない means 'must' or 'have to'. Colloquially shortened to なきゃ or なくちゃ."
        },
        {
            "question": "What is the meaning of 親切 (しんせつ)?",
            "options": ["strict", "kind", "busy", "quiet"],
            "answer": "kind",
            "explanation": "親切 (shinsetsu) is a na-adjective meaning 'kind' or 'kindness'. E.g., 親切な人 = a kind person."
        },
    ],
    "N3": [
        {
            "question": "What does 〜のに express?",
            "options": ["reason", "contrast/disappointment", "purpose", "condition"],
            "answer": "contrast/disappointment",
            "explanation": "のに expresses that the result was contrary to expectation. E.g., 勉強したのに落ちた = studied hard but still failed."
        },
        {
            "question": "Choose the correct meaning of 把握する (はあくする):",
            "options": ["to forget", "to grasp/understand", "to refuse", "to postpone"],
            "answer": "to grasp/understand",
            "explanation": "把握する (haaku suru) means to grasp, comprehend, or have a firm understanding of something."
        },
        {
            "question": "Which expression lists multiple reasons (non-exhaustive)?",
            "options": ["〜ので", "〜のに", "〜し", "〜から"],
            "answer": "〜し",
            "explanation": "〜し is used to list multiple reasons or characteristics, implying there are more not mentioned."
        },
    ],
    "N2": [
        {
            "question": "What does 〜にもかかわらず mean?",
            "options": ["as a result of", "in spite of / despite", "according to", "in addition to"],
            "answer": "in spite of / despite",
            "explanation": "にもかかわらず is an N2 formal expression meaning 'despite' or 'in spite of', often used in written Japanese."
        },
        {
            "question": "What is the nuance of 〜ものの?",
            "options": ["reason", "concession ('although, but...')", "purpose", "result"],
            "answer": "concession ('although, but...')",
            "explanation": "〜ものの acknowledges a fact in the first clause but indicates an unexpected or contrasting result."
        },
    ],
    "N1": [
        {
            "question": "What does 逡巡 (しゅんじゅん) mean?",
            "options": ["determination", "hesitation/vacillation", "concentration", "admiration"],
            "answer": "hesitation/vacillation",
            "explanation": "逡巡 (shunjun) is a formal/literary term for hesitation or being unable to make up one's mind."
        },
        {
            "question": "What does 俯瞰 (ふかん) refer to?",
            "options": ["a narrow perspective", "bird's-eye view / overview", "close examination", "introspection"],
            "answer": "bird's-eye view / overview",
            "explanation": "俯瞰 (fukan) literally means 'to look down from above' — used figuratively for a broad, high-level perspective."
        },
    ]
}

JLPT_LEVEL_INFO = {
    "N5": {
        "description": "Basic Japanese proficiency",
        "kanji": "~100 kanji",
        "vocabulary": "~800 words",
        "grammar_points": "~80 patterns",
        "listening": "Understand simple conversations spoken slowly",
        "reading": "Read hiragana, katakana, and basic kanji",
        "exam_format": "Language Knowledge (vocabulary/grammar): 25 min | Listening: 30 min | Reading: 50 min",
        "recommended_study": "150–200 hours",
        "tips": ["Master hiragana and katakana first", "Learn the most common 100 kanji", "Use the Genki I textbook or similar"]
    },
    "N4": {
        "description": "Elementary Japanese — basic conversation ability",
        "kanji": "~300 kanji",
        "vocabulary": "~1,500 words",
        "grammar_points": "~170 patterns",
        "listening": "Understand basic everyday conversations",
        "reading": "Read short texts on familiar topics",
        "exam_format": "Language Knowledge (vocabulary/grammar): 30 min | Listening: 35 min | Reading: 60 min",
        "recommended_study": "300–500 hours",
        "tips": ["Complete Genki I and II", "Practice て-form, conditional forms, and causative/passive", "Build 1,500 word vocabulary"]
    },
    "N3": {
        "description": "Intermediate — can handle everyday situations",
        "kanji": "~650 kanji",
        "vocabulary": "~3,750 words",
        "grammar_points": "~245 patterns",
        "listening": "Follow conversations about familiar topics at natural speed",
        "reading": "Read newspaper headlines and simple articles",
        "exam_format": "Language Knowledge (vocabulary/grammar): 30 min | Listening: 40 min | Reading: 70 min",
        "recommended_study": "450–700 hours",
        "tips": ["Read NHK Web Easy (やさしい日本語)", "Study keigo (polite language) basics", "Expand vocabulary with Anki N3 decks"]
    },
    "N2": {
        "description": "Upper-intermediate — can understand materials used in daily life and near-natural speech",
        "kanji": "~1,000 kanji",
        "vocabulary": "~6,000 words",
        "grammar_points": "~280+ patterns",
        "listening": "Follow natural-speed conversations on a wide range of topics",
        "reading": "Comprehend newspaper articles, editorials, and complex instructions",
        "exam_format": "Language Knowledge (vocabulary/grammar): 35 min | Listening: 50 min | Reading: 105 min",
        "recommended_study": "600–1,200 hours",
        "tips": ["Read authentic Japanese newspapers (朝日新聞, NHK)", "Learn business Japanese expressions", "Study advanced grammar with Nihongo So-matome N2"]
    },
    "N1": {
        "description": "Advanced — can understand Japanese used in a broad range of situations",
        "kanji": "~2,000 kanji",
        "vocabulary": "~10,000+ words",
        "grammar_points": "~300+ patterns",
        "listening": "Understand complex conversations, news, lectures at natural speed",
        "reading": "Read abstract texts, literature, academic papers",
        "exam_format": "Language Knowledge (vocabulary/grammar): 35 min | Listening: 60 min | Reading: 105 min",
        "recommended_study": "1,700–2,600 hours from zero",
        "tips": ["Read literary fiction and newspapers daily", "Watch NHK news without subtitles", "Study 四字熟語 (yojijukugo) and complex grammar like にほかならない"]
    }
}


def register_jlpt_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def get_jlpt_level_info(level: str) -> dict:
        """
        Get comprehensive information about a JLPT level: required kanji, vocabulary,
        grammar points, exam format, study hours, and study tips.

        Args:
            level: JLPT level — 'N5', 'N4', 'N3', 'N2', or 'N1'
        """
        level = level.upper().strip()
        if level not in JLPT_LEVEL_INFO:
            return {
                "error": f"Invalid level '{level}'.",
                "valid_levels": list(JLPT_LEVEL_INFO.keys())
            }
        return {"level": level, **JLPT_LEVEL_INFO[level]}

    @mcp.tool()
    def generate_quiz(level: str, question_count: int = 3) -> dict:
        """
        Generate a JLPT practice quiz with multiple-choice questions.
        Questions cover vocabulary, grammar, particles, and kanji.

        Args:
            level: JLPT level — 'N5', 'N4', 'N3', 'N2', or 'N1'
            question_count: Number of questions (default: 3, max: 10)
        """
        level = level.upper().strip()
        if level not in QUIZ_BANK:
            return {
                "error": f"No quiz questions available for level '{level}'.",
                "available_levels": list(QUIZ_BANK.keys())
            }

        bank = QUIZ_BANK[level]
        question_count = max(1, min(question_count, min(10, len(bank))))
        selected = random.sample(bank, question_count)

        return {
            "level": level,
            "question_count": question_count,
            "instructions": "Select the correct answer for each question. Explanations are included for learning.",
            "questions": [
                {
                    "number": i + 1,
                    "question": q["question"],
                    "options": q["options"],
                    "correct_answer": q["answer"],
                    "explanation": q["explanation"]
                }
                for i, q in enumerate(selected)
            ]
        }

    @mcp.tool()
    def create_study_plan(current_level: str, target_level: str, weeks_available: int = 12) -> dict:
        """
        Create a personalized JLPT study plan based on your current and target level.

        Args:
            current_level: Your current JLPT level or 'N0' if beginner (e.g., 'N0', 'N5', 'N4', 'N3', 'N2')
            target_level: The JLPT level you want to achieve (e.g., 'N5', 'N4', 'N3', 'N2', 'N1')
            weeks_available: Number of weeks until the exam or goal (default: 12)
        """
        level_order = ["N0", "N5", "N4", "N3", "N2", "N1"]
        current_level = current_level.upper().strip()
        target_level = target_level.upper().strip()

        if current_level not in level_order or target_level not in level_order:
            return {"error": "Invalid level. Use N0 (beginner), N5, N4, N3, N2, or N1."}

        current_idx = level_order.index(current_level)
        target_idx = level_order.index(target_level)

        if target_idx <= current_idx:
            return {"error": "Target level must be higher than current level."}

        levels_to_cover = level_order[current_idx + 1: target_idx + 1]
        weeks_per_level = max(1, weeks_available // len(levels_to_cover))

        weekly_hours = 10  # assumed 10 hrs/week
        total_study_hours = weekly_hours * weeks_available

        plan = {
            "current_level": current_level,
            "target_level": target_level,
            "weeks_available": weeks_available,
            "estimated_weekly_hours": weekly_hours,
            "total_estimated_hours": total_study_hours,
            "levels_to_cover": levels_to_cover,
            "weekly_breakdown": [],
            "resources": {
                "textbooks": ["Genki I & II (N5/N4)", "Minna no Nihongo (N5/N4/N3)", "Nihongo So-matome series (N3–N1)", "Shin Kanzen Master (N2/N1)"],
                "apps": ["Anki (custom JLPT decks)", "WaniKani (kanji)", "Bunpro (grammar)", "Duolingo (supplementary)"],
                "websites": ["JLPT Sensei (jlptsensei.com)", "Tae Kim's Grammar Guide", "NHK Web Easy (やさしい日本語)", "Jisho.org (dictionary)"],
                "practice_tests": ["JLPT official practice workbooks", "jlpt.jp official sample questions", "nihongo-mondai.com"]
            }
        }

        week = 1
        for level in levels_to_cover:
            info = JLPT_LEVEL_INFO.get(level, {})
            weeks_for_level = weeks_per_level

            for w in range(1, weeks_for_level + 1):
                progress = w / weeks_for_level
                if progress < 0.33:
                    phase = "Foundation"
                    focus = f"Vocabulary building ({info.get('vocabulary', '?')} words target) + Kanji ({info.get('kanji', '?')})"
                elif progress < 0.67:
                    phase = "Grammar"
                    focus = f"Grammar patterns ({info.get('grammar_points', '?')} target) + Reading practice"
                else:
                    phase = "Review & Practice"
                    focus = "Full mock tests + weak point reinforcement + listening practice"

                plan["weekly_breakdown"].append({
                    "week": week,
                    "level_focus": level,
                    "phase": phase,
                    "focus": focus,
                    "daily_tasks": [
                        "30 min: Anki flashcard review (vocabulary/kanji)",
                        "30 min: Grammar study from textbook",
                        "20 min: Reading practice (level-appropriate text)",
                        "20 min: Listening practice (podcasts/NHK)"
                    ]
                })
                week += 1

        return plan

    @mcp.tool()
    def check_answer(question: str, user_answer: str, level: str = "N5") -> dict:
        """
        Check a quiz answer and provide detailed feedback and explanation.

        Args:
            question: The quiz question text (must match exactly from generate_quiz output)
            user_answer: The answer the user selected
            level: JLPT level of the question — 'N5', 'N4', 'N3', 'N2', or 'N1' (default: 'N5')
        """
        level = level.upper().strip()
        bank = QUIZ_BANK.get(level, [])

        for q in bank:
            if q["question"].strip() == question.strip():
                is_correct = q["answer"].strip() == user_answer.strip()
                return {
                    "question": question,
                    "your_answer": user_answer,
                    "correct_answer": q["answer"],
                    "is_correct": is_correct,
                    "result": "✓ Correct!" if is_correct else "✗ Incorrect",
                    "explanation": q["explanation"],
                    "all_options": q["options"]
                }

        return {
            "question": question,
            "error": "Question not found in the quiz bank. Make sure the question text matches exactly.",
            "level_searched": level
        }
