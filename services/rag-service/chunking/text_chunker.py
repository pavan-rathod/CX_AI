"""
TextChunker - splits long documents into overlapping chunks
suitable for embedding and vector storage.

Strategy:
    1. RecursiveCharacterTextSpliter (primary) - respects sentence and paragraph boundaries as much as possible
    2. Fixed-size fallback - when primary splitter is unavailable

Each chunk is returned as a dict:
    {
        "chunk_index": int,
        "text": str,
        "char_start": int,
        "char_end": int,
        "token_count": int <- Approximate
        "overlap_with_prev": bool,
    }
"""

import re 
import logging
from config import config

logger = logging.getLogger(__name__)

class TextChunker:
    """
    Splits text into overlapping chunks of configurable size.
    Tries to honour sentence/paragraph boundaries.
    """

    # Natural split boundaries, tried in order (most to least preferred)
    _SEPARATORS = ["\\n\\n", "\\n", ". ", "? ", "! ", ": ", ", ", " ", ""]

    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP

        # Validate
        if self.chunk_overlap >= self.chunk_size:
            self.chunk_overlap = self.chunk_size // 5
            logger.warning("chunk_overlap >= chunk_size; reset to %d", self.chunk_overlap)

    # --- Public API ---
    def split(self, text: str) -> list[dict]:
        """
        Split text into chunks.
        Returns list of chunk dicts (see module docstring for schema).
        """
        if not text or not text.strip():
            return []

        text = text.strip()

        # Try LangChain splitter first
        try:
            return self._langchain_split(text)
        except Exception as exc:
            logger.debug("LangChain splitter unavailable (%s) - using fallback", exc)
        return self._fallback_split(text)

    def split_many(self, texts: list[str]) -> list[list[dict]]:
        """Split multiple texts, returning a list of chunk-lists."""
        return [self.split(t) for t in texts]

    def estimate_chunk_count(self, text: str) -> int:
        """Estimate number of chunks without actually splitting."""
        chars = len(text)
        step = max(1, self.chunk_size - self.chunk_overlap)
        return max(1, (chars + step - 1) // step)

    # --- LangChain path ---
    def _langchain_split(self, text: str) -> list[dict]:
        from langchain.text_spliter import RecursiveCharacterTextSplitter  # pyright: ignore[reportMissingImports]

        splitter = RecursiveCharacterTextSplitter(
            chunk_size = self.chunk_size,
            chunk_overlap = self.chunk_overlap,
            separators = self._SEPARATORS,
            length_function = len,
            is_separator_regex = False,
        )
        raw_chunks = splitter.split_text(text)
        return self._annotate_chunks(text, raw_chunks)

    # --- Fallback path ---
    def _fallback_split(self, text: str) -> list[dict]:
        """
        Pure-Python recursive character splitter.
        Tries each separator in order; falls back to hard slicing.
        """
        chunks = self._recursive_split(text, self._SEPARATORS)
        merged = self._merge_short_chunks(chunks)
        return self._annotate_chunks(text, merged)

    def _recursive_split(self, text: str, separators: list) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text]
        if not separators:
            # Hard split
            return [text[i:i + self.chunk_size]
                    for i in range(0, len(text), self.chunk_size - self.chunk_overlap)]

        sep = separators[0]
        remaining = separators[1:]

        if sep == "":
            parts = list(text)
        else:
            parts = text.split(sep)

        chunks, current = [], ""
        for part in parts:
            segment = part + (sep if sep != "" else "")
            if len(current) + len(segment) <= self.chunk_size:
                current += segment
            else: 
                if current:
                    if len(current) > self.chunk_size:
                        chunks.extend(self._recursive_split(current, remaining))
                    else:
                        chunks.append(current)
                current = segment

        if current:
            chunks.append(current)
        return chunks

    def _merge_short_chunks(self, chunks: list) -> list:
        """Merge chunks that are too short into the previous one."""
        min_size = self.chunk_size // 4 
        merged = []
        for chunk in chunks:
            if merged and len(merged[-1]) < min_size:
                merged[-1] += " " + chunk 
            else:
                merged.append(chunk)
        return merged

    # --- Annotation ---
    def _annotate_chunks(self, original: str, raw_chunks: list) -> list[dict]:
        """Add metadata to each raw chunk string."""
        result = []
        search_from = 0

        for i, chunk_text in enumerate(raw_chunks):
            chunk_text = chunk_text.strip()
            if not chunk_text:
                continue

            # Find position in original text
            pos = original.find(chunk_text[:40], search_from)
            if pos == -1:
                pos = search_from
            end = pos + len(chunk_text)
            search_from = max(0, end - self.chunk_overlap)

            result.append({
                "chunk_index": i,
                "text": chunk_text,
                "char_start": pos,
                "char_end": end,
                "char_count": len(chunk_text),
                "token_count": max(1, len(chunk_text) // 4),
                "overlap_with_prev": i > 0 and self.chunk_overlap > 0,
            })
        return result

    