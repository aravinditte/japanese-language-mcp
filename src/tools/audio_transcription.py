"""
Real-time Japanese audio transcription tool for the Japanese Language MCP Server.

Pipeline:
  Microphone / loopback audio
    → faster-whisper (STT, Japanese, CUDA/CPU)
      → raw Japanese text
        → tokenizer (morphological analysis via fugashi/MeCab)
          → to_romaji (pykakasi Hepburn romanization)
            → analyze_text_difficulty (JLPT level estimation)
              → structured MCP response

Design notes:
  - faster-whisper is imported LAZILY inside every function that needs it.
    This is mandatory on Windows/CUDA — importing at module level causes a
    silent process crash when another CUDA context (PyTorch, ctranslate2) is
    already initialised.  See: github.com/SYSTRAN/faster-whisper/issues/1003
  - A single module-level WhisperModel singleton is cached after first load
    to avoid reloading the 2 GB weights on every MCP tool call.
  - sounddevice is used for cross-platform audio capture (loopback + mic).
  - All heavy imports are guarded with try/except so the server starts even
    without the optional dependencies installed.

Required (optional) packages:
  pip install faster-whisper sounddevice numpy
  pip install fugashi unidic-lite     # tokenisation
  pip install pykakasi                # romaji
  # For GPU (RTX 3050 / CUDA 11.8):
  pip install torch --index-url https://download.pytorch.org/whl/cu118
"""

from __future__ import annotations

import io
import os
import queue
import tempfile
import threading
import time
import wave
from typing import Optional

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Lazy dependency checks
# ---------------------------------------------------------------------------

def _check_dep(module_name: str) -> bool:
    import importlib
    return importlib.util.find_spec(module_name) is not None

HAS_FASTER_WHISPER = _check_dep("faster_whisper")
HAS_SOUNDDEVICE   = _check_dep("sounddevice")
HAS_NUMPY         = _check_dep("numpy")
HAS_PYKAKASI      = _check_dep("pykakasi")
HAS_FUGASHI       = _check_dep("fugashi")

# ---------------------------------------------------------------------------
# Singleton Whisper model cache
# ---------------------------------------------------------------------------

_whisper_model = None
_whisper_lock  = threading.Lock()

def _get_whisper_model(model_size: str = "small", device: str = "auto", compute_type: str = "auto"):
    """
    Load (or return cached) WhisperModel.
    Import is intentionally deferred inside this function to avoid the
    Windows CUDA silent-crash bug with faster-whisper.
    """
    global _whisper_model

    if not HAS_FASTER_WHISPER:
        raise RuntimeError(
            "faster-whisper is not installed. Run:\n"
            "  pip install faster-whisper\n"
            "For GPU (CUDA 11.8):\n"
            "  pip install torch --index-url https://download.pytorch.org/whl/cu118"
        )

    with _whisper_lock:
        if _whisper_model is not None:
            return _whisper_model

        # Lazy import — MUST be inside function on Windows + CUDA
        from faster_whisper import WhisperModel  # noqa: PLC0415

        # Auto-detect best device + compute type
        if device == "auto":
            try:
                import torch  # noqa: PLC0415
                device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                device = "cpu"

        if compute_type == "auto":
            compute_type = "float16" if device == "cuda" else "int8"

        _whisper_model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
        )
        return _whisper_model


def _reset_whisper_model():
    """Unload the cached model (useful when switching model sizes)."""
    global _whisper_model
    with _whisper_lock:
        _whisper_model = None


# ---------------------------------------------------------------------------
# Audio capture helpers
# ---------------------------------------------------------------------------

def _record_audio_chunk(duration_seconds: float, sample_rate: int = 16000,
                         device_index: Optional[int] = None) -> bytes:
    """
    Record `duration_seconds` of audio from the default (or specified) input device.
    Returns raw PCM bytes at 16-bit / 16 kHz / mono — the format faster-whisper expects.
    """
    if not HAS_SOUNDDEVICE or not HAS_NUMPY:
        raise RuntimeError(
            "sounddevice and numpy are required for audio capture.\n"
            "Run: pip install sounddevice numpy"
        )

    import numpy as np      # noqa: PLC0415
    import sounddevice as sd  # noqa: PLC0415

    frames = sd.rec(
        int(duration_seconds * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
        device=device_index,
        blocking=True,
    )

    # Convert numpy int16 array → bytes
    return frames.tobytes()


def _pcm_bytes_to_wav(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw PCM bytes in a WAV container so faster-whisper can read them."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)   # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _run_pipeline(
    japanese_text: str,
    include_tokenization: bool,
    include_difficulty: bool,
) -> dict:
    """
    Run the post-STT NLP pipeline on transcribed Japanese text.
    Calls the tokenizer and JLPT difficulty analyzer from other tool modules.
    """
    result: dict = {}

    # --- Romaji ---
    if HAS_PYKAKASI:
        try:
            import pykakasi  # noqa: PLC0415
            kks = pykakasi.kakasi()
            parts = kks.convert(japanese_text)
            result["romaji"] = " ".join(p.get("hepburn", p["orig"]) for p in parts).strip()
            result["hiragana"] = "".join(p.get("hira", p["orig"]) for p in parts)
        except Exception as e:
            result["romaji_error"] = str(e)
    else:
        result["romaji_note"] = "pykakasi not installed — run: pip install pykakasi"

    # --- Tokenisation (MeCab via fugashi) ---
    if include_tokenization:
        if HAS_FUGASHI:
            try:
                import fugashi  # noqa: PLC0415
                tagger = fugashi.Tagger()
                tokens = []
                for word in tagger(japanese_text):
                    feature = word.feature
                    tokens.append({
                        "surface":     word.surface,
                        "reading":     feature.kana   if hasattr(feature, "kana")  and feature.kana  else word.surface,
                        "base_form":   feature.lemma  if hasattr(feature, "lemma") and feature.lemma else word.surface,
                        "part_of_speech": feature.pos1 if hasattr(feature, "pos1") else "unknown",
                        "pos_detail":  feature.pos2  if hasattr(feature, "pos2") else "",
                    })
                result["tokenization"] = {
                    "token_count": len(tokens),
                    "tokens": tokens,
                }
            except Exception as e:
                result["tokenization_error"] = str(e)
        else:
            result["tokenization_note"] = "fugashi not installed — run: pip install fugashi unidic-lite"

    # --- JLPT difficulty ---
    if include_difficulty:
        try:
            from tools.translation import _estimate_difficulty  # type: ignore[import]
        except ImportError:
            _estimate_difficulty = None

        # Inline implementation so this module is self-contained even if
        # translation.py is not importable in the caller's path.
        kanji_chars    = [c for c in japanese_text if "\u4e00" <= c <= "\u9fff" or "\u3400" <= c <= "\u4dbf"]
        hiragana_chars = [c for c in japanese_text if "\u3041" <= c <= "\u3096"]
        katakana_chars = [c for c in japanese_text if "\u30a1" <= c <= "\u30f6"]
        total = len(japanese_text.replace(" ", "").replace("\n", ""))

        n1_markers = ["に際して", "にあたり", "を踏まえ", "にもかかわらず", "をもって", "ならびに", "かねない", "にほかならない"]
        n2_markers = ["に対して", "によって", "において", "をめぐって", "に伴い", "に従い", "に関して", "ものの", "ところが"]
        n3_markers = ["ために", "ながら", "ところで", "ものだ", "ことになる", "わけだ", "はずだ", "だけでなく"]
        n4_markers = ["なければならない", "てしまう", "てもいい", "てみる", "ておく", "てくれる", "てもらう", "ていただく"]
        n5_markers = ["ですか", "ません", "ました", "ている", "てください", "だから", "でも", "から"]

        found = {
            "N1": [m for m in n1_markers if m in japanese_text],
            "N2": [m for m in n2_markers if m in japanese_text],
            "N3": [m for m in n3_markers if m in japanese_text],
            "N4": [m for m in n4_markers if m in japanese_text],
            "N5": [m for m in n5_markers if m in japanese_text],
        }

        score = (
            len(kanji_chars) * 2 +
            len(found["N1"]) * 10 +
            len(found["N2"]) * 7  +
            len(found["N3"]) * 5  +
            len(found["N4"]) * 3  +
            len(found["N5"]) * 1
        )

        if found["N1"] or score > 40:
            level = "N1 (Advanced)"
        elif found["N2"] or score > 25:
            level = "N2 (Upper-Intermediate)"
        elif found["N3"] or score > 15:
            level = "N3 (Intermediate)"
        elif found["N4"] or score > 7:
            level = "N4 (Elementary)"
        else:
            level = "N5 (Beginner)"

        result["difficulty"] = {
            "estimated_jlpt_level":  level,
            "complexity_score":      score,
            "kanji_count":           len(kanji_chars),
            "hiragana_count":        len(hiragana_chars),
            "katakana_count":        len(katakana_chars),
            "kanji_density_percent": round(len(kanji_chars) / total * 100, 1) if total else 0,
            "grammar_patterns_detected": {k: v for k, v in found.items() if v},
        }

    return result


# ---------------------------------------------------------------------------
# MCP tool registration
# ---------------------------------------------------------------------------

def register_audio_transcription_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def transcribe_microphone(
        duration_seconds: float = 5.0,
        model_size: str = "small",
        device: str = "auto",
        compute_type: str = "auto",
        vad_filter: bool = True,
        include_tokenization: bool = True,
        include_difficulty: bool = True,
        audio_device_index: Optional[int] = None,
    ) -> dict:
        """
        Record audio from the microphone (or loopback device) for a fixed duration,
        transcribe it as Japanese using faster-whisper, then automatically pipe the
        result through the MeCab tokenizer and JLPT difficulty analyzer.

        Returns Japanese text, Romaji, morphological tokens, and estimated JLPT level
        in a single structured response.

        Args:
            duration_seconds:    How many seconds of audio to capture (default: 5.0, max: 60)
            model_size:          Whisper model size — 'tiny', 'base', 'small' (default), 'medium'
                                 RTX 3050 (4 GB VRAM) recommendation: 'small' (2 GB VRAM)
            device:              'auto' (detect CUDA/CPU), 'cuda', or 'cpu'
            compute_type:        'auto', 'float16' (GPU), or 'int8' (CPU)
            vad_filter:          Remove silent segments before transcription (default: True).
                                 Set False if audio is noisy / non-speech is being filtered out.
            include_tokenization: Run MeCab tokenizer on the transcribed text (default: True)
            include_difficulty:   Run JLPT difficulty analyzer on the transcribed text (default: True)
            audio_device_index:  sounddevice device index — None uses the system default input.
                                 Call list_audio_devices to find device indices.
        """
        duration_seconds = max(0.5, min(float(duration_seconds), 60.0))

        if not HAS_SOUNDDEVICE or not HAS_NUMPY:
            return {
                "error": "sounddevice and numpy are required for microphone capture.",
                "install": "pip install sounddevice numpy",
                "alternative": "Use transcribe_audio_file to transcribe an existing WAV/MP3 file instead."
            }

        if not HAS_FASTER_WHISPER:
            return {
                "error": "faster-whisper is not installed.",
                "install": "pip install faster-whisper",
                "gpu_install": "pip install torch --index-url https://download.pytorch.org/whl/cu118"
            }

        try:
            # 1. Record audio
            capture_start = time.perf_counter()
            pcm = _record_audio_chunk(duration_seconds, sample_rate=16000, device_index=audio_device_index)
            capture_elapsed = round(time.perf_counter() - capture_start, 2)

            # 2. Wrap PCM → WAV in a temp file (faster-whisper needs a file path or numpy array)
            wav_bytes = _pcm_bytes_to_wav(pcm, sample_rate=16000)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(wav_bytes)
                tmp_path = tmp.name

            # 3. Transcribe with faster-whisper
            model = _get_whisper_model(model_size=model_size, device=device, compute_type=compute_type)

            transcribe_start = time.perf_counter()
            segments, info = model.transcribe(
                tmp_path,
                language="ja",
                beam_size=5,
                vad_filter=vad_filter,
                vad_parameters={"min_silence_duration_ms": 300},
                temperature=0.0,  # Required fix for Windows CUDA silent-crash
            )

            japanese_text = "".join(seg.text for seg in segments).strip()
            transcribe_elapsed = round(time.perf_counter() - transcribe_start, 2)

            os.unlink(tmp_path)

            if not japanese_text:
                return {
                    "transcribed": False,
                    "message": "No speech detected in the audio.",
                    "tip": "Try setting vad_filter=false if audio is noisy or has background music.",
                    "audio_duration_seconds": duration_seconds,
                    "capture_time_seconds": capture_elapsed,
                    "transcription_time_seconds": transcribe_elapsed,
                    "whisper_language_confidence": round(info.language_probability, 3),
                }

            # 4. NLP pipeline
            pipeline_start = time.perf_counter()
            nlp = _run_pipeline(japanese_text, include_tokenization, include_difficulty)
            pipeline_elapsed = round(time.perf_counter() - pipeline_start, 2)

            return {
                "transcribed": True,
                "japanese_text": japanese_text,
                **nlp,
                "metadata": {
                    "audio_duration_seconds":     duration_seconds,
                    "whisper_model":              model_size,
                    "whisper_device":             device,
                    "whisper_compute_type":       compute_type,
                    "detected_language":          info.language,
                    "language_confidence":        round(info.language_probability, 3),
                    "capture_time_seconds":       capture_elapsed,
                    "transcription_time_seconds": transcribe_elapsed,
                    "pipeline_time_seconds":      pipeline_elapsed,
                    "vad_filter":                 vad_filter,
                },
            }

        except Exception as e:
            return {"error": str(e), "tip": "Check that your microphone is connected and not in use by another app."}


    @mcp.tool()
    def transcribe_audio_file(
        file_path: str,
        model_size: str = "small",
        device: str = "auto",
        compute_type: str = "auto",
        language: str = "ja",
        vad_filter: bool = True,
        include_tokenization: bool = True,
        include_difficulty: bool = True,
    ) -> dict:
        """
        Transcribe an audio file (WAV, MP3, M4A, FLAC, OGG, etc.) using faster-whisper,
        then pipe the result through the MeCab tokenizer and JLPT difficulty analyzer.

        Useful for batch transcription of recorded meetings, lectures, or study material
        without needing a live microphone.

        Args:
            file_path:            Absolute path to the audio file on disk.
            model_size:           Whisper model — 'tiny', 'base', 'small' (default), 'medium'.
            device:               'auto', 'cuda', or 'cpu'.
            compute_type:         'auto', 'float16' (GPU), or 'int8' (CPU).
            language:             Source language code — 'ja' for Japanese (default).
                                  Use 'auto' for multi-language files.
            vad_filter:           Enable VAD silence removal (default: True).
            include_tokenization: Run MeCab tokenizer (default: True).
            include_difficulty:   Run JLPT difficulty analyzer (default: True).
        """
        if not HAS_FASTER_WHISPER:
            return {
                "error": "faster-whisper is not installed.",
                "install": "pip install faster-whisper",
            }

        if not os.path.isfile(file_path):
            return {"error": f"File not found: {file_path}"}

        try:
            model = _get_whisper_model(model_size=model_size, device=device, compute_type=compute_type)

            transcribe_start = time.perf_counter()
            lang_arg = None if language == "auto" else language
            segments, info = model.transcribe(
                file_path,
                language=lang_arg,
                beam_size=5,
                vad_filter=vad_filter,
                vad_parameters={"min_silence_duration_ms": 300},
                temperature=0.0,
            )

            # Collect all segment texts and timestamps
            segment_list = []
            full_text = ""
            for seg in segments:
                segment_list.append({
                    "start": round(seg.start, 2),
                    "end":   round(seg.end, 2),
                    "text":  seg.text.strip(),
                })
                full_text += seg.text

            full_text = full_text.strip()
            transcribe_elapsed = round(time.perf_counter() - transcribe_start, 2)

            if not full_text:
                return {
                    "transcribed": False,
                    "file": file_path,
                    "message": "No speech detected.",
                    "tip": "Try vad_filter=false or check that the file contains Japanese speech.",
                }

            # NLP pipeline
            nlp = _run_pipeline(full_text, include_tokenization, include_difficulty)

            return {
                "transcribed": True,
                "file": file_path,
                "japanese_text": full_text,
                "segments": segment_list,
                **nlp,
                "metadata": {
                    "whisper_model":              model_size,
                    "detected_language":          info.language,
                    "language_confidence":        round(info.language_probability, 3),
                    "audio_duration_seconds":     round(info.duration, 2) if hasattr(info, "duration") else None,
                    "transcription_time_seconds": transcribe_elapsed,
                    "segment_count":              len(segment_list),
                    "vad_filter":                 vad_filter,
                },
            }

        except Exception as e:
            return {"error": str(e)}


    @mcp.tool()
    def transcribe_stream(
        chunk_duration_seconds: float = 3.0,
        total_chunks: int = 5,
        model_size: str = "small",
        device: str = "auto",
        compute_type: str = "auto",
        vad_filter: bool = False,
        include_tokenization: bool = False,
        include_difficulty: bool = True,
        audio_device_index: Optional[int] = None,
    ) -> dict:
        """
        Capture and transcribe audio in sequential chunks for a simulated real-time experience.
        Each chunk is transcribed immediately after capture and the results are aggregated.

        This is the best tool for live meeting/lecture transcription. Set include_tokenization=False
        for lower latency (tokenization adds ~100–400ms per chunk).

        Args:
            chunk_duration_seconds:  Length of each audio chunk in seconds (default: 3.0)
            total_chunks:            Number of chunks to capture (default: 5 → 15 seconds total).
                                     Max: 20 chunks.
            model_size:              Whisper model size (default: 'small' — recommended for RTX 3050).
            device:                  'auto', 'cuda', or 'cpu'.
            compute_type:            'auto', 'float16' (GPU), or 'int8' (CPU).
            vad_filter:              VAD silence filter — default False for streaming (prevents
                                     over-filtering in noisy real-time environments).
            include_tokenization:    Run MeCab on each chunk (default: False for lower latency).
            include_difficulty:      Run JLPT difficulty on the full transcript (default: True).
            audio_device_index:      sounddevice device index (None = system default).
        """
        total_chunks = max(1, min(int(total_chunks), 20))
        chunk_duration_seconds = max(0.5, min(float(chunk_duration_seconds), 15.0))

        if not HAS_SOUNDDEVICE or not HAS_NUMPY:
            return {
                "error": "sounddevice and numpy are required.",
                "install": "pip install sounddevice numpy",
            }

        if not HAS_FASTER_WHISPER:
            return {
                "error": "faster-whisper is not installed.",
                "install": "pip install faster-whisper",
            }

        try:
            model = _get_whisper_model(model_size=model_size, device=device, compute_type=compute_type)
        except Exception as e:
            return {"error": f"Failed to load Whisper model: {e}"}

        chunks_output = []
        full_transcript = ""
        total_start = time.perf_counter()

        for i in range(1, total_chunks + 1):
            chunk_start = time.perf_counter()

            try:
                # Capture chunk
                pcm = _record_audio_chunk(chunk_duration_seconds, sample_rate=16000, device_index=audio_device_index)
                wav_bytes = _pcm_bytes_to_wav(pcm)

                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp.write(wav_bytes)
                    tmp_path = tmp.name

                # Transcribe
                segments, info = model.transcribe(
                    tmp_path,
                    language="ja",
                    beam_size=5,
                    vad_filter=vad_filter,
                    vad_parameters={"min_silence_duration_ms": 300},
                    temperature=0.0,
                )
                chunk_text = "".join(seg.text for seg in segments).strip()
                os.unlink(tmp_path)

                chunk_elapsed = round(time.perf_counter() - chunk_start, 2)
                full_transcript += chunk_text + " "

                chunk_result: dict = {
                    "chunk": i,
                    "japanese_text": chunk_text,
                    "transcription_time_seconds": chunk_elapsed,
                    "language_confidence": round(info.language_probability, 3),
                }

                # Optional per-chunk NLP
                if chunk_text and include_tokenization:
                    nlp = _run_pipeline(chunk_text, include_tokenization=True, include_difficulty=False)
                    chunk_result["romaji"]       = nlp.get("romaji", "")
                    chunk_result["tokenization"] = nlp.get("tokenization", {})
                elif chunk_text and HAS_PYKAKASI:
                    import pykakasi  # noqa: PLC0415
                    kks = pykakasi.kakasi()
                    parts = kks.convert(chunk_text)
                    chunk_result["romaji"] = " ".join(p.get("hepburn", p["orig"]) for p in parts).strip()

                chunks_output.append(chunk_result)

            except Exception as e:
                chunks_output.append({"chunk": i, "error": str(e)})

        full_transcript = full_transcript.strip()
        total_elapsed = round(time.perf_counter() - total_start, 2)

        # Full-transcript JLPT difficulty
        difficulty = None
        if include_difficulty and full_transcript:
            nlp = _run_pipeline(full_transcript, include_tokenization=False, include_difficulty=True)
            difficulty = nlp.get("difficulty")
            full_romaji = nlp.get("romaji", "")
        elif full_transcript and HAS_PYKAKASI:
            import pykakasi  # noqa: PLC0415
            kks = pykakasi.kakasi()
            parts = kks.convert(full_transcript)
            full_romaji = " ".join(p.get("hepburn", p["orig"]) for p in parts).strip()
        else:
            full_romaji = ""

        return {
            "transcribed": True,
            "full_transcript": {
                "japanese": full_transcript,
                "romaji":   full_romaji,
            },
            "jlpt_difficulty": difficulty,
            "chunks": chunks_output,
            "summary": {
                "total_chunks":         total_chunks,
                "total_audio_seconds":  round(total_chunks * chunk_duration_seconds, 1),
                "total_elapsed_seconds": total_elapsed,
                "real_time_factor":     round(total_elapsed / (total_chunks * chunk_duration_seconds), 2),
                "whisper_model":        model_size,
            },
        }


    @mcp.tool()
    def list_audio_devices() -> dict:
        """
        List all available audio input and output devices on this system.
        Use the device index from this list with transcribe_microphone or transcribe_stream
        to select a specific microphone, virtual audio cable, or loopback device.

        On Windows, loopback capture (system audio / speaker output) is supported via
        virtual audio devices like VB-Cable or WASAPI loopback.
        """
        if not HAS_SOUNDDEVICE:
            return {
                "error": "sounddevice is not installed.",
                "install": "pip install sounddevice",
            }

        try:
            import sounddevice as sd  # noqa: PLC0415
            devices = sd.query_devices()
            default_input  = sd.default.device[0]
            default_output = sd.default.device[1]

            input_devices  = []
            output_devices = []

            for i, dev in enumerate(devices):
                entry = {
                    "index":          i,
                    "name":           dev["name"],
                    "host_api":       sd.query_hostapis(dev["hostapi"])["name"],
                    "max_channels":   dev["max_input_channels"] or dev["max_output_channels"],
                    "default_sample_rate": int(dev["default_samplerate"]),
                    "is_default":     i in (default_input, default_output),
                }
                if dev["max_input_channels"] > 0:
                    entry["type"] = "input"
                    entry["is_default_input"] = (i == default_input)
                    input_devices.append(entry)
                if dev["max_output_channels"] > 0:
                    entry["type"] = "output"
                    entry["is_default_output"] = (i == default_output)
                    output_devices.append(entry)

            return {
                "input_devices":        input_devices,
                "output_devices":       output_devices,
                "default_input_index":  default_input,
                "default_output_index": default_output,
                "usage_tip": (
                    "Pass the 'index' value of your chosen mic or loopback device "
                    "as audio_device_index in transcribe_microphone or transcribe_stream. "
                    "On Windows, look for 'CABLE Output' or 'Stereo Mix' for loopback capture."
                ),
            }

        except Exception as e:
            return {"error": str(e)}


    @mcp.tool()
    def get_whisper_model_info() -> dict:
        """
        Return information about the currently loaded Whisper model and system capabilities.
        Useful for diagnosing setup issues or deciding which model size to use.
        """
        info: dict = {
            "faster_whisper_installed": HAS_FASTER_WHISPER,
            "sounddevice_installed":    HAS_SOUNDDEVICE,
            "numpy_installed":          HAS_NUMPY,
            "pykakasi_installed":       HAS_PYKAKASI,
            "fugashi_installed":        HAS_FUGASHI,
            "model_loaded":             _whisper_model is not None,
        }

        # GPU info
        try:
            import torch  # noqa: PLC0415
            info["cuda_available"] = torch.cuda.is_available()
            if torch.cuda.is_available():
                info["gpu_name"]        = torch.cuda.get_device_name(0)
                info["gpu_vram_total_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2)
                info["gpu_vram_free_gb"]  = round(
                    (torch.cuda.get_device_properties(0).total_memory - torch.cuda.memory_allocated(0)) / 1e9, 2
                )
        except ImportError:
            info["cuda_available"] = False
            info["cuda_note"] = "torch not installed — GPU detection unavailable"

        info["model_size_recommendations"] = {
            "tiny":   "~1 GB VRAM — fastest, lower accuracy",
            "base":   "~1 GB VRAM — good for testing",
            "small":  "~2 GB VRAM — recommended for RTX 3050 (4 GB)",
            "medium": "~3 GB VRAM — higher accuracy, tight on 4 GB VRAM with other models",
            "large-v3": "~5 GB VRAM — best accuracy, requires 6+ GB VRAM",
        }

        info["install_guide"] = {
            "base_deps":  "pip install faster-whisper sounddevice numpy",
            "tokenizer":  "pip install fugashi unidic-lite",
            "romaji":     "pip install pykakasi",
            "gpu_torch":  "pip install torch --index-url https://download.pytorch.org/whl/cu118",
        }

        return info
