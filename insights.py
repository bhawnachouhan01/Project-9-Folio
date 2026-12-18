"""Local, reproducible analysis of the selected English sources."""
import csv
import io
import re
from collections import Counter
from datetime import datetime
from functools import lru_cache
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

STOP = set("the a and is this that have has of from with an or its will was as at be by to for on into about are were had not out more said their they which can but you our his her than all what how when new been who over after also".split())


@lru_cache(maxsize=1)
def analyzer():
    """Load the packaged English lexicon once. It never receives API keys."""
    return SentimentIntensityAnalyzer()


def tone(text):
    """Return a VADER label and compound score, not an investment signal."""
    score = analyzer().polarity_scores(text)["compound"]
    return ("Positive" if score >= .05 else "Negative" if score <= -.05 else "Neutral", score)


def words(text):
    return [w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in STOP]


def extract(text, count=3):
    """Rank sentences by frequent terms, then restore original reading order."""
    sentences = list(dict.fromkeys(s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()))
    freq = Counter(words(text))
    def rank(index):
        tokens = words(sentences[index])
        return sum(freq[t] for t in set(tokens)) / max(1, len(tokens))**.5
    best = sorted(range(len(sentences)), key=rank, reverse=True)[:count]
    return [sentences[i] for i in sorted(best)]


def profile(rows):
    """Measure this sample only. Unknown publication dates never become today."""
    daily, publishers, tones, terms = Counter(), Counter(), Counter(), Counter()
    for row in rows:
        try:
            daily[datetime.fromisoformat(row["date"].replace("Z", "+00:00")).date().isoformat()] += 1
        except ValueError:
            pass
        if row["source"] not in ("Unknown publisher", "Pasted text"):
            publishers[row["source"]] += 1
        tones[row["tone"]] += 1
        terms.update(sorted(set(words(row["title"]+" "+row["description"]))))
    return daily, publishers, tones, terms


def evidence_csv(rows):
    """Create an Excel-friendly UTF-8 file. Neutralize formula prefixes."""
    output = io.StringIO()
    fields = ["id", "title", "source", "date", "url", "tone", "score", "description"]
    writer = csv.writer(output)
    writer.writerow(fields)
    for row in rows:
        values = []
        for field in fields:
            value = row.get(field, "")
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            values.append(value)
        writer.writerow(values)
    return output.getvalue().encode("utf-8-sig")
