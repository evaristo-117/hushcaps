"""Translates captions on this computer. Only with --translate.

The models are OPUS-MT, of the University of Helsinki (Apache 2.0), run with
CTranslate2 on the processor. A whole sentence goes in at a time, because half a
sentence cannot be translated, and its words are then given times again.
"""

import importlib.util

from .lines import MOST_WORDS

ENDS = ".?!…"


def available():
    return all(importlib.util.find_spec(x) for x in ("ctranslate2", "sentencepiece"))


class Translator:
    def __init__(self, folder):
        import ctranslate2
        import sentencepiece

        self.cut = sentencepiece.SentencePieceProcessor(model_file=str(folder / "source.spm"))
        self.join = sentencepiece.SentencePieceProcessor(model_file=str(folder / "target.spm"))
        self.model = ctranslate2.Translator(
            str(folder), device="cpu", compute_type="int8", inter_threads=1, intra_threads=2
        )

    def __call__(self, texts):
        pieces = [[*self.cut.encode(t, out_type=str), "</s>"] for t in texts]
        results = self.model.translate_batch(pieces, beam_size=4, max_decoding_length=200)
        return [self.join.decode(r.hypotheses[0]).replace("▁", " ").strip() for r in results]


def sentences(words, gap):
    """Splits [(second, word)] where a sentence ends, or where nobody speaks."""
    found, now = [], []
    for at, word in words:
        if now and at - now[-1][0] > gap:
            found.append(now)
            now = []
        now.append((at, word))
        if word.rstrip("\"'»”)]")[-1:] in ENDS:
            found.append(now)
            now = []
        elif len(now) >= MOST_WORDS:
            # No full stops, as in many automatic ones: at the last comma, if any
            n = next((i for i in range(len(now), 8, -1) if now[i - 1][1][-1] in ",;:"), len(now))
            found.append(now[:n])
            now = now[n:]
    return [s for s in [*found, now] if s]


def is_note(words):
    """[Music], (Applause), ♪: nothing to translate."""
    text = " ".join(w for _, w in words)
    return not any(c.isalpha() for c in text) or (text[0] == "[" and text[-1] == "]")


def spread(source, text):
    """Gives the words of `text` the times of the sentence it translates."""
    words = text.split()
    total = sum(map(len, words)) or 1
    timed, before = [], 0
    for word in words:
        timed.append((source[before * len(source) // total][0], word))
        before += len(word)
    return timed
