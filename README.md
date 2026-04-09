# 🇯🇵 Japanese Language Tools MCP Server

A production-grade [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server that exposes **20 Japanese language tools** to any MCP-compatible AI — Claude Desktop, Cursor, Continue, or your own MCP client.

Built for engineers and language learners who want powerful Japanese NLP capabilities directly inside their AI workflows.

---

## Features at a Glance

| Category | Tools |
|---|---|
| **Tokenization & Script** | `tokenize_japanese`, `to_romaji`, `extract_kanji`, `detect_script_types` |
| **Grammar** | `explain_particle`, `list_all_particles`, `conjugate_verb`, `explain_grammar_pattern` |
| **Dictionary** | `lookup_word`, `get_jlpt_vocabulary`, `search_kanji`, `generate_flashcards` |
| **Translation & Text** | `translate_to_english`, `translate_to_japanese`, `convert_kana`, `analyze_text_difficulty`, `normalize_japanese_text` |
| **JLPT Study** | `get_jlpt_level_info`, `generate_quiz`, `create_study_plan`, `check_answer` |

---

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/aravinditte/japanese-language-mcp.git
cd japanese-language-mcp
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Optional: Install tokenizer and Romaji support

```bash
# For tokenize_japanese (MeCab-based tokenization)
pip install fugashi unidic-lite

# For to_romaji (kanji/kana → Romaji)
pip install pykakasi
```

### 3. Run the server (test it directly)

```bash
cd src
python server.py
```

The server communicates over **stdio** — no port binding needed.

---

## Connect to Claude Desktop

Add to your Claude Desktop config:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`  
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "japanese-language-tools": {
      "command": "python",
      "args": ["C:\\path\\to\\japanese-language-mcp\\src\\server.py"]
    }
  }
}
```

Then restart Claude Desktop. You will see the tools available in the MCP panel.

---

## Tool Reference

### Tokenization & Script Analysis

#### `tokenize_japanese(text)`
Tokenize Japanese text using MeCab morphological analysis.  
Returns: surface form, reading, dictionary form, part-of-speech.  
*Requires: `fugashi unidic-lite`*

```
Input:  "日本語を勉強しています"
Output: 5 tokens with POS, readings, base forms
```

#### `to_romaji(text, output_mode="hepburn")`
Convert Japanese (kanji/kana) to Romaji.  
Modes: `hepburn` (default), `kunrei`, `passport`.  
*Requires: `pykakasi`*

```
Input:  "東京は面白い"
Output: romaji="tōkyō wa omoshiroi", hiragana="とうきょうはおもしろい"
```

#### `extract_kanji(text)`
Extract all unique kanji from text with Unicode codepoints.

#### `detect_script_types(text)`
Breakdown of character types (hiragana/katakana/kanji/latin/digits) with percentages.

---

### Grammar

#### `explain_particle(particle)`
Explain any Japanese particle with function, example, and JLPT level.  
Supported: `は が を に で の と も か から まで より ね よ`

#### `conjugate_verb(verb, verb_type="auto")`
Full conjugation table for any Japanese verb.  
Forms: masu, te, ta (past), nai (negative), ba (conditional), potential, passive, causative, imperative.

```
Input:  verb="食べる", type="ichidan"
Output: 食べます / 食べて / 食べた / 食べない / 食べれば / 食べられる / ...
```

#### `explain_grammar_pattern(pattern)`
Reference for grammar patterns:  
`て+いる` `たい` `なければならない` `ながら` `ので` `ば` `たら` `のに` `し` `から` `けど` `なら`

---

### Dictionary & Vocabulary

#### `lookup_word(word, include_examples=True)`
Live dictionary lookup via [Jisho.org API](https://jisho.org/api).  
Returns: readings, meanings, JLPT level, parts of speech.  
*Requires internet.*

#### `get_jlpt_vocabulary(level, limit=20)`
Built-in vocabulary list for N5–N1 with readings and meanings.

#### `search_kanji(kanji)`
Look up a single kanji: on/kun readings, meanings, stroke count, JLPT level, grade.

#### `generate_flashcards(level, count=5)`
Random JLPT vocabulary flashcards (front: word, back: reading + meaning).

---

### Translation & Text Processing

#### `translate_to_english(text)`
Japanese → English via [MyMemory API](https://mymemory.translated.net) (free, no API key).

#### `translate_to_japanese(text, source_lang="en")`
English → Japanese translation.

#### `convert_kana(text, direction)`
Hiragana ↔ Katakana conversion.  
Directions: `hiragana_to_katakana` | `katakana_to_hiragana`

#### `analyze_text_difficulty(text)`
Estimates JLPT level (N5–N1) based on kanji density and grammar pattern detection.

#### `normalize_japanese_text(text)`
Converts full-width ASCII to half-width, normalizes ideographic spaces.

---

### JLPT Study Tools

#### `get_jlpt_level_info(level)`
Full breakdown: kanji count, vocabulary target, grammar points, exam format, study hours, tips.

#### `generate_quiz(level, question_count=3)`
Multiple-choice quiz with explanations. Covers vocabulary, grammar, kanji, particles.

#### `create_study_plan(current_level, target_level, weeks_available=12)`
Personalized week-by-week study plan with daily tasks, resources, and phased approach.

```
Input:  current_level="N4", target_level="N2", weeks_available=16
Output: 16-week plan covering N3 → N2 with Foundation / Grammar / Review phases
```

#### `check_answer(question, user_answer, level)`
Validates a quiz answer and returns a detailed explanation.

---

## Architecture

```
japanese-language-mcp/
├── src/
│   ├── server.py              # FastMCP server entry point
│   └── tools/
│       ├── __init__.py
│       ├── tokenizer.py       # tokenize_japanese, to_romaji, extract_kanji, detect_script_types
│       ├── grammar.py         # explain_particle, conjugate_verb, explain_grammar_pattern
│       ├── dictionary.py      # lookup_word, get_jlpt_vocabulary, search_kanji, generate_flashcards
│       ├── translation.py     # translate_*, convert_kana, analyze_text_difficulty, normalize
│       └── jlpt.py            # get_jlpt_level_info, generate_quiz, create_study_plan, check_answer
├── requirements.txt
├── pyproject.toml
├── claude_desktop_config.json  # Ready-to-use Claude Desktop config snippet
├── .gitignore
└── README.md
```

The server uses [FastMCP](https://github.com/modelcontextprotocol/python-sdk) — each tool is a Python function decorated with `@mcp.tool()`, auto-discovered at startup. Transport is `stdio` for local use.

---

## Dependencies

| Package | Purpose | Required |
|---|---|---|
| `mcp[cli]>=1.6.0` | MCP framework | Yes |
| `httpx>=0.27.0` | API calls (dictionary, translation) | Yes |
| `fugashi` + `unidic-lite` | MeCab tokenization | Optional |
| `pykakasi` | Romaji conversion | Optional |
| `transformers` + `torch` | Offline translation (MarianMT) | Optional |

---

## Example Prompts (Claude Desktop)

Once connected, try these in Claude:

- *"Tokenize this Japanese sentence: 日本語は面白いです"*
- *"Conjugate the verb 書く in all forms"*
- *"Look up the word 勉強 in the dictionary"*
- *"Generate a 5-question N3 JLPT quiz"*
- *"Create a 12-week study plan to go from N4 to N2"*
- *"What is the kanji density and difficulty level of this paragraph? [paste text]"*
- *"Explain the difference between は and が"*
- *"Convert this hiragana to katakana: あいうえお"*

---

## License

MIT License — free to use, modify, and distribute.

---

## Author

Built by [Aravind](https://github.com/aravinditte) as a portfolio MCP server for Japanese NLP — part of preparation for MCP engineering work at AI startups in Japan.
