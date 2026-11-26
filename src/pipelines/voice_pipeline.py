import io
import logging

import librosa
import numpy as np
import streamlit as st
from resemblyzer import VoiceEncoder, preprocess_wav

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MIN_SEGMENT_SECONDS = 1.5
SILENCE_TOP_DB = 30
MATCH_THRESHOLD = 0.75  # Calibrate with real recordings.
MARGIN = 0.05  # Minimum gap between the best and second-best scores.


@st.cache_resource
def load_voice_encoder():
    return VoiceEncoder()


def _load_audio(audio_bytes):
    audio, _ = librosa.load(io.BytesIO(audio_bytes), sr=SAMPLE_RATE, mono=True)
    return audio


def _embed(encoder, audio):
    wav = preprocess_wav(audio, source_sr=SAMPLE_RATE)
    if wav.size == 0:
        return None
    return encoder.embed_utterance(wav)


def _normalize(vec):
    vec = np.asarray(vec, dtype=np.float64)
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


def get_voice_embedding(audio_bytes):
    """Return an embedding list from audio bytes, or None on failure."""
    try:
        encoder = load_voice_encoder()
        emb = _embed(encoder, _load_audio(audio_bytes))
        return None if emb is None else emb.tolist()
    except Exception:
        logger.exception("Voice embedding generation failed")
        st.error("Voice processing failed. Please record again.")
        return None


def identify_speaker(embedding, candidates, threshold=MATCH_THRESHOLD):
    """Return (student_id, score), or (None, best_score) when no speaker matches."""
    if embedding is None or not candidates:
        return None, 0.0

    query = _normalize(embedding)
    scores = {
        sid: float(np.dot(query, _normalize(emb)))
        for sid, emb in candidates.items()
        if emb is not None
    }
    if not scores:
        return None, 0.0

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_sid, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else -1.0

    if best_score >= threshold and best_score - second_score >= MARGIN:
        return best_sid, best_score
    return None, best_score


def process_bulk_audio(audio_bytes, candidates, threshold=MATCH_THRESHOLD):
    """Return detected speakers and skipped count; results is None if audio is unusable."""
    try:
        encoder = load_voice_encoder()
        audio = _load_audio(audio_bytes)
    except Exception:
        logger.exception("Bulk audio load failed")
        st.error("Could not load the audio. Please record again.")
        return None, 0

    min_len = int(MIN_SEGMENT_SECONDS * SAMPLE_RATE)
    intervals = [
        (start, end)
        for start, end in librosa.effects.split(audio, top_db=SILENCE_TOP_DB)
        if end - start >= min_len
    ]
    if not intervals:
        return None, 0

    results = {}
    skipped = 0
    processed = 0

    for start, end in intervals:
        try:
            emb = _embed(encoder, audio[start:end])
        except Exception:
            logger.exception("Segment embedding failed")
            skipped += 1
            continue

        if emb is None:
            skipped += 1
            continue

        processed += 1
        sid, score = identify_speaker(emb, candidates, threshold)
        if sid is not None and score > results.get(sid, -1.0):
            results[sid] = score

    return (results if processed else None), skipped
