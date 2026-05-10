from __future__ import annotations

import re
from collections import Counter


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "but",
    "by",
    "for",
    "from",
    "has",
    "have",
    "i",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "we",
    "with",
    "you",
    "this",
    "they",
    "them",
    "was",
    "will",
    "your",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [part.strip() for part in parts if part.strip()]


def summarize_transcript(text: str, max_sentences: int = 3) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return "No transcript text was provided."
    if len(sentences) <= max_sentences:
        return " ".join(sentences)

    word_counts = Counter(
        word.lower()
        for word in re.findall(r"[A-Za-z']+", text)
        if word.lower() not in STOPWORDS and len(word) > 2
    )

    scored: list[tuple[float, str]] = []
    for sentence in sentences:
        words = re.findall(r"[A-Za-z']+", sentence.lower())
        if not words:
            continue
        score = sum(word_counts[word] for word in words)
        scored.append((score / len(words), sentence))

    ranked = [sentence for _, sentence in sorted(scored, key=lambda item: item[0], reverse=True)]
    picked = ranked[:max_sentences]
    return " ".join(picked) if picked else " ".join(sentences[:max_sentences])


def extract_action_items(text: str) -> list[str]:
    lines = [line.strip(" -\t") for line in text.splitlines() if line.strip()]
    candidates: list[str] = []

    for line in lines:
        lower = line.lower()
        if any(marker in lower for marker in ["todo", "action", "follow up", "next step", "need to", "please"]):
            candidates.append(line)

    if candidates:
        return candidates[:5]

    sentences = split_sentences(text)
    return sentences[:3]

