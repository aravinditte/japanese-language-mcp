"""
Japanese Language Tools MCP Server
===================================
A production-grade MCP server exposing Japanese language tools to any MCP-compatible AI.

Tools exposed:
  Tokenization & Script Analysis:
    - tokenize_japanese        : MeCab-based morphological analysis
    - to_romaji                : Kanji/kana → Romaji (Hepburn / Kunrei / Passport)
    - extract_kanji            : Extract and describe kanji from text
    - detect_script_types      : Breakdown of hiragana/katakana/kanji/latin composition

  Grammar:
    - explain_particle         : Explain a Japanese particle with examples
    - list_all_particles       : List all supported particles
    - conjugate_verb           : Full verb conjugation table (godan/ichidan/irregular)
    - explain_grammar_pattern  : Grammar pattern reference (〜て+いる, 〜たい, 〜ば, etc.)

  Dictionary & Vocabulary:
    - lookup_word              : Jisho.org API lookup (readings, meanings, JLPT level)
    - get_jlpt_vocabulary      : Built-in vocabulary lists per JLPT level
    - search_kanji             : Kanji detail lookup (readings, stroke count, grade)
    - generate_flashcards      : Randomized JLPT vocabulary flashcards

  Translation & Text:
    - translate_to_english     : Japanese → English (MyMemory API)
    - translate_to_japanese    : English → Japanese (MyMemory API)
    - convert_kana             : Hiragana ↔ Katakana conversion
    - analyze_text_difficulty  : Estimate JLPT difficulty level of a text
    - normalize_japanese_text  : Full-width → half-width, whitespace normalization

  JLPT Study:
    - get_jlpt_level_info      : Comprehensive info per JLPT level
    - generate_quiz            : Multiple-choice JLPT quiz generator
    - create_study_plan        : Personalized JLPT study plan
    - check_answer             : Quiz answer checker with explanation

  Real-Time Audio Transcription (faster-whisper pipeline):
    - transcribe_microphone    : Record from mic → STT → tokenizer → JLPT difficulty
    - transcribe_audio_file    : Transcribe WAV/MP3/M4A → STT → tokenizer → JLPT difficulty
    - transcribe_stream        : Chunked real-time streaming transcription (best for live meetings)
    - list_audio_devices       : List all system audio input/output devices
    - get_whisper_model_info   : Check installation status and GPU capabilities

Transport: stdio (default) — compatible with Claude Desktop, Cursor, and any MCP host.
"""

from mcp.server.fastmcp import FastMCP

from tools.tokenizer import register_tokenizer_tools
from tools.grammar import register_grammar_tools
from tools.dictionary import register_dictionary_tools
from tools.translation import register_translation_tools
from tools.jlpt import register_jlpt_tools
from tools.audio_transcription import register_audio_transcription_tools

# Initialize the MCP server
mcp = FastMCP(
    name="japanese-language-tools",
    instructions=(
        "This server provides Japanese language processing tools for tokenization, "
        "grammar analysis, dictionary lookup, translation, kana conversion, JLPT study, "
        "and real-time audio transcription. "
        "All tools work with standard Japanese text (kanji, hiragana, katakana, or romaji). "
        "Some tools (lookup_word, translate_*, search_kanji) require an internet connection. "
        "Audio transcription tools require: pip install faster-whisper sounddevice numpy. "
        "Tokenization requires: pip install fugashi unidic-lite. "
        "Romaji conversion requires: pip install pykakasi. "
        "Call get_whisper_model_info to check the installation status before using audio tools. "
        "For RTX 3050 / 4 GB VRAM, use model_size='small' and device='cuda'."
    )
)

# Register all tool groups
register_tokenizer_tools(mcp)
register_grammar_tools(mcp)
register_dictionary_tools(mcp)
register_translation_tools(mcp)
register_jlpt_tools(mcp)
register_audio_transcription_tools(mcp)


if __name__ == "__main__":
    mcp.run(transport="stdio")
