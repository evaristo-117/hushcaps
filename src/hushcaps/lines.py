"""Cuts running text into short lines that are comfortable to read.

A line is final: once it is out it never changes. So it is only given when the
words in it are settled and there is a good place to end it.
"""

ENOUGH = 44  # letters: with this many, a line ends at the best place so far
MOST_WORDS = 30  # of a sentence without full stops, to translate it
SENTENCE = 13  # the shortest line that ends in a full stop

# Words that lean on the next one. A line does not end in them if it can be helped.
LEANING = set(
    """
a al ante bajo como con cuando de del desde donde e el ella en entre era es esa ese esta
este está fue ha han hasta hay la las le les lo los más me mi muy ni no nos o para pero por
porque que se ser si sin sobre son su sus tan te tu u un una unas unos y ya
an and are as at be but by for from had has have his in is it its my not of on or our so
that the their this to was we were when which who will with you your
au aux avec ce ces cette dans des du elle est et il ils je leur ma mais ne nous ou par pas
plus pour quand qui sa sont sur un une vous
aber als am an auf aus bei das dem den der die ein eine einen er für hat ich ihr im ist
mit nicht oder sich sie sind und von war wenn wie wir zu zum zur
""".split()
)


def _length(words):
    return sum(len(w) + 1 for w in words) - 1


def _bare(word):
    return "".join(c for c in word if c.isalnum()).lower()


def most(enough=ENOUGH):
    """The longest a line can be."""
    return round(enough * 1.4)


def line_end(words, settled, last=False, enough=ENOUGH):
    """How many of the first `settled` words make a line; 0 = wait for more.

    `last` means nothing else is coming for now, so what is left goes out.
    """
    if settled <= 0:
        return 0
    longest = most(enough)
    clause = round(enough * 0.64)  # the shortest line that does not end a sentence
    if last and _length(words[:settled]) <= longest:
        return settled
    good = 0
    fits = 1  # a single endless word still has to go out
    for n in range(1, settled + 1):
        length = _length(words[:n])
        if length > longest:
            break
        fits = n
        mark = words[n - 1][-1]
        if (mark in ".?!…" and length >= SENTENCE) or (mark in ",;:" and length >= clause):
            return n
        if length >= clause and _bare(words[n - 1]) not in LEANING:
            good = n
    if _length(words[:settled]) < enough:
        return 0
    return good or fits
