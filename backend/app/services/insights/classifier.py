"""
Issue classification, churn-intent detection, keyword extraction and industry detection.

Rule-based and fully explainable: every decision comes from the keyword / phrase lists in taxonomy.py,
so you can always say which words caused a category. No model downloads are needed.
"""
import re
from collections import Counter
from functools import lru_cache

from app.services.insights.taxonomy import GENERIC, OTHER, PACKS

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
DOMAIN_WEIGHT = 1.2


def normalize_text(text: str) -> str:
    text = (text or "").replace("\u2019", "'").replace("\u2018", "'").lower()
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text_lower: str):
    return _TOKEN_RE.findall(text_lower)


def stem(tok: str) -> str:
    """A tiny stemmer: charge / charges / charged / charging all become 'charg'."""
    if len(tok) <= 3:
        return tok
    t = tok
    for suf in ("ing", "ed", "es", "ly", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            t = t[: -len(suf)]
            break
    if len(t) > 4 and t.endswith("e"):
        t = t[:-1]
    if len(t) > 3 and t[-1] == t[-2] and t[-1] not in "lsz":
        t = t[:-1]
    return t


@lru_cache(maxsize=None)
def _index(industry: str):
    """Compile the category list for an industry: domain categories first, then the generic ones."""
    pack = PACKS.get(industry, PACKS["generic"])
    items = [(c, DOMAIN_WEIGHT) for c in pack["categories"]] + [(c, 1.0) for c in GENERIC]
    return [
        {"cat": c, "weight": w, "stems": {stem(k) for k in c["keywords"].split()}, "phrases": [p.lower() for p in c["phrases"]]}
        for c, w in items
    ]


def classify_issue(text_lower: str, tokens, industry: str):
    """Return (category, score, matched_terms). Category is OTHER when nothing matches."""
    stems = {}
    for tok in tokens:
        stems.setdefault(stem(tok), tok)
    best, best_score, best_hits = None, 0.0, []
    for entry in _index(industry):
        score, hits = 0.0, []
        for st in entry["stems"] & stems.keys():
            score += 1.0
            hits.append(stems[st])
        for ph in entry["phrases"]:
            if ph in text_lower:
                score += 2.0
                hits.append(ph)
        score *= entry["weight"]
        if score > best_score:
            best, best_score, best_hits = entry["cat"], score, hits
    if best is None or best_score < 1.0:
        return OTHER, 0.0, []
    return best, round(best_score, 2), best_hits


# ----------------------------------------------------------------------------- churn intent
_INHERENT = ("never again", "fed up", "had enough", "last straw", "not renew", "won't renew", "do not renew",
             "no longer a customer", "taking my business", "stopped using", "stop using")
_CHURN_PHRASES = _INHERENT + (
    "port out", "porting out", "port my number", "mnp", "close my account", "closing my account", "close the account",
    "switch to", "switching to", "switch provider", "switch back", "move to another", "moving to", "i am leaving",
    "i'm leaving", "we are leaving", "will leave", "going to leave", "want to leave", "planning to leave",
    "thinking of leaving", "thinking about leaving", "leave this network", "leave the company", "look for another",
    "find another", "other provider", "another provider", "another company", "another bank", "another airline",
    "another hotel", "another vendor", "competitor", "terminate my", "terminating my", "unsubscribe", "disconnect my",
    "deactivate my", "lose a customer", "lost a customer", "walk away", "end my subscription", "last time i",
)
_PHRASE_RES = [(ph, re.compile(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])")) for ph in _CHURN_PHRASES]
_CANCEL_RE = re.compile(r"\bcancel(?:l?ing|l?ed)?\s+(?:my|the|our|this)?\s*(\w+)")
_CANCEL_CHURN_OBJECTS = {"subscription", "service", "plan", "account", "membership", "contract", "connection", "line",
                         "sim", "card", "policy", "package", "pack", "broadband", "internet", "insurance", "number", "it"}
_NEGATORS = {"not", "never", "no", "don't", "dont", "won't", "wont", "wouldn't", "wouldnt", "can't", "cant"}


def detect_churn_intent(text_lower: str, sentiment_label: str):
    """Return (True, matched phrase) when the customer says they may leave. Positive comments never count."""
    if sentiment_label == "POSITIVE":
        return False, ""
    for ph, pattern in _PHRASE_RES:
        m = pattern.search(text_lower)
        if not m:
            continue
        if ph not in _INHERENT:
            before = text_lower[: m.start()].split()[-3:]
            if any(w in _NEGATORS for w in before):
                continue
        return True, ph
    for m in _CANCEL_RE.finditer(text_lower):
        before = text_lower[: m.start()].split()[-3:]
        if m.group(1) in _CANCEL_CHURN_OBJECTS and not any(w in _NEGATORS for w in before):
            return True, "cancel " + m.group(1)
    return False, ""


# ----------------------------------------------------------------------------- keywords
STOPWORDS = set("""
a about above after again all also am an and any are as at be because been before being below between both but by can cannot
could did do does doing down during each few for from further get got had has have having he her here hers him his how i if
in into is it its just me more most my no nor not now of off on once only or other our ours out over own same she should so
some such than that the their theirs them then there these they this those through to too under until up very was we were
what when where which while who whom why will with would you your yours yet really still even much many every thing things
one two three four five six seven eight nine ten please thanks thank today yesterday tomorrow day days time times week weeks
month months year years ago since take took taken give gave given made make makes like want wanted need needed using used
use say said says told tell going gone came come comes back always never ever already however though although per via etc
last near nobody anyone someone nothing everything anything keep keeps kept next first second morning evening night
nobody around within without hours hour minutes minute weeks week half whole same another let lot lots bit got getting
""".split())
_FILLER = {"service", "customer", "customers", "company", "product", "issue", "issues", "problem", "problems", "experience",
           "good", "bad", "great", "poor", "worst", "best", "excellent", "terrible", "horrible", "awful", "amazing", "nice",
           "happy", "unhappy", "disappointed", "satisfied", "love", "hate", "highly", "recommend", "recommended"}


def content_terms(tokens):
    """Meaningful words of a comment (no stop words, numbers or sentiment filler)."""
    return [t for t in tokens if len(t) >= 3 and t not in STOPWORDS and t not in _FILLER and not t.isdigit() and "'" not in t]


def top_terms(counter: Counter, n: int, min_count: int = 2):
    return [{"term": t, "count": c} for t, c in counter.most_common(n) if c >= min_count]


# ----------------------------------------------------------------------------- industry detection
def detect_industry(texts, sample: int = 600):
    """Pick the industry pack whose hint words appear in the most comments. Returns a dict for the UI."""
    sample_texts = [normalize_text(t) for t in texts[:sample] if t]
    if not sample_texts:
        return {"key": "generic", "label": PACKS["generic"]["label"], "confidence": "low", "scores": {}}
    hint_stems = {k: {stem(w) for w in v["hints"].split()} for k, v in PACKS.items() if v["hints"]}
    cover = Counter()
    for text in sample_texts:
        stems = {stem(t) for t in tokenize(text)}
        for key, hs in hint_stems.items():
            if stems & hs:
                cover[key] += 1
    scores = {k: round(cover[k] / len(sample_texts), 3) for k in hint_stems}
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    top_key, top_score = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0.0
    if top_score < 0.08:
        key, conf = "generic", "low"
    else:
        key = top_key
        conf = "high" if top_score >= 0.25 and top_score >= 1.4 * second else "medium"
    return {"key": key, "label": PACKS[key]["label"], "confidence": conf, "scores": scores}
