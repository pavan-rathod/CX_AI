"""
Insights analyzer: turn a parsed table into per-comment results plus the executive dashboard payload.

Pure Python (no Flask or database), so it is easy to test. The route layer stores the returned `items`
and `summary`.

Per comment:  sentiment + emotion  ->  issue category  ->  churn intent  ->  severity  ->  priority
Overall:      KPIs, trend, issue catalogue with solutions, strengths, churn block, segment breakdowns,
              keywords, executive summary and a ranked action plan.
"""
import re
from collections import Counter, defaultdict

from app.services.insights.classifier import (classify_issue, content_terms, detect_churn_intent, detect_industry,
                                              normalize_text, tokenize, top_terms)
from app.services.insights.dataset import parse_date
from app.services.insights.taxonomy import PACKS
from app.services.nlp.sentiment_engine import SentimentEngine

MIN_TEXT_LEN = 5
MAX_TEXT_LEN = 5000
SEVERITY_LABELS = {1: "LOW", 2: "MEDIUM", 3: "HIGH", 4: "CRITICAL"}
_ESCALATING = {"worst", "unacceptable", "terrible", "horrible", "furious", "ridiculous", "scam", "fraud", "pathetic", "disgusting",
               "never", "again", "useless", "cheated", "harassment", "unprofessional", "fed", "nightmare"}
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = SentimentEngine(use_transformers=False)  # rule-based: fast enough for tens of thousands of rows
    return _engine


def clean_comment(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _pct(n, d):
    return round(100.0 * n / d, 1) if d else 0.0


def _shorten(text, n=240):
    return text if len(text) <= n else text[: n - 1].rstrip() + "\u2026"


def _to_float(value):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _bucket(d, granularity):
    if granularity == "day":
        return d.isoformat()
    if granularity == "week":
        return (d.fromordinal(d.toordinal() - d.weekday())).isoformat()
    return d.replace(day=1).isoformat()


def analyze_table(table: dict, roles: dict, industry: str = "auto", filename: str = "", max_rows: int = 50000) -> dict:
    names, body = table["names"], table["body"]
    ti, di, ri, ci = roles["text"], roles["date"], roles["rating"], roles["customer"]
    dim_idx = roles["dimensions"]
    engine = _get_engine()

    # ---- 1. read and clean the rows
    kept, skipped = [], 0
    for idx, row in enumerate(body):
        text = clean_comment(row[ti] if ti < len(row) else "")
        if len(text) < MIN_TEXT_LEN:
            skipped += 1
            continue
        if len(kept) >= max_rows:
            break
        kept.append((idx, text[:MAX_TEXT_LEN], row))
    truncated = len(body) - skipped > len(kept)
    if not kept:
        from app.utils.import_parser import ImportParseError
        raise ImportParseError(f"No usable feedback text found in column '{names[ti]}' (cells shorter than {MIN_TEXT_LEN} characters are skipped)")

    # ---- 2. industry
    detected = None
    if industry in (None, "", "auto"):
        detected = detect_industry([t for _, t, _ in kept])
        industry = detected["key"]
    elif industry not in PACKS:
        industry = "generic"
    pack = PACKS[industry]

    # ---- 3. analyse every comment
    items = []
    stats = {"sent": Counter(), "emo": Counter(), "sev": Counter()}
    issues = defaultdict(lambda: {"cat": None, "pos": 0, "neu": 0, "neg": 0, "churn": 0, "crit": 0, "high": 0,
                                  "kw": Counter(), "examples": [], "dims": defaultdict(Counter)})
    strengths = defaultdict(lambda: {"cat": None, "n": 0, "examples": []})
    dim_stats = {j: defaultdict(lambda: Counter()) for j in dim_idx}
    trend = defaultdict(lambda: Counter())
    neg_words, pos_words, neg_bigrams, pos_bigrams = Counter(), Counter(), Counter(), Counter()
    customers = defaultdict(lambda: {"neg": 0, "churn": 0, "issues": Counter()})
    ratings, dated = [], []
    parsed_dates = []
    dayfirst, serial = roles.get("dayfirst", True), roles.get("serial_dates", False)

    for idx, text, row in kept:
        s = engine.analyze(text)
        label, conf, emotion = s["sentiment_label"], float(s.get("sentiment_score") or 0.6), s.get("emotion") or "neutral"
        rating_raw = _to_float(row[ri]) if ri is not None and ri < len(row) else None
        if rating_raw is not None and label == "NEUTRAL" and roles.get("rating_max"):
            norm = rating_raw / roles["rating_max"]
            if norm <= 0.4:
                label, conf = "NEGATIVE", 0.6
            elif norm >= 0.8:
                label, conf = "POSITIVE", 0.6
        polarity = conf if label == "POSITIVE" else -conf if label == "NEGATIVE" else 0.0

        tl = normalize_text(text)
        tokens = tokenize(tl)
        cat, score, hits = classify_issue(tl, tokens, industry)
        churn, signal = detect_churn_intent(tl, label)

        severity = ""
        sev_val = 0
        if label == "NEGATIVE":
            sev_val = cat["severity"] + (1 if churn else 0) + (1 if sum(1 for t in tokens if t in _ESCALATING) >= 2 else 0)
            sev_val = min(sev_val, 4)
            severity = SEVERITY_LABELS[sev_val]
        priority = round((sev_val + (1.5 if churn else 0) + conf) if label == "NEGATIVE" else 0.0, 2)

        d = None
        if di is not None and di < len(row):
            d = parse_date(row[di], dayfirst, serial)
        cust = row[ci].strip()[:120] if ci is not None and ci < len(row) and row[ci].strip() else None
        dims = {names[j]: row[j].strip()[:60] for j in dim_idx if j < len(row) and row[j].strip()}

        items.append({"row_index": idx, "text": text, "sentiment_label": label, "polarity": round(polarity, 3), "emotion": emotion,
                      "issue_key": cat["key"], "issue_label": cat["label"], "severity": severity, "churn_intent": churn,
                      "churn_signal": signal[:80], "priority": priority, "event_date": d, "rating": rating_raw,
                      "customer_ref": cust, "dims": dims or None, "keywords": [h for h in hits[:5]]})

        # ---- aggregate
        stats["sent"][label] += 1
        stats["emo"][emotion] += 1
        if label == "NEGATIVE":
            stats["sev"][severity] += 1
        if rating_raw is not None:
            ratings.append(rating_raw)
        if d:
            parsed_dates.append(d)
            dated.append((d, label))
        for j in dim_idx:
            if j < len(row) and row[j].strip():
                dim_stats[j][row[j].strip()[:60]][label] += 1

        terms = content_terms(tokens)
        term_set = set(terms)
        pairs = {f"{a} {b}" for a, b in zip(tokens, tokens[1:]) if a in term_set and b in term_set}
        if label == "NEGATIVE":
            neg_words.update(term_set)
            neg_bigrams.update(pairs)
        elif label == "POSITIVE":
            pos_words.update(term_set)
            pos_bigrams.update(pairs)

        rec = issues[cat["key"]]
        rec["cat"] = cat
        if label == "NEGATIVE":
            rec["neg"] += 1
            rec["churn"] += 1 if churn else 0
            rec["crit"] += 1 if severity == "CRITICAL" else 0
            rec["high"] += 1 if severity == "HIGH" else 0
            rec["kw"].update(h for h in hits if " " not in h)
            rec["examples"].append((priority, idx, text, severity, churn, cust))
            for name, val in dims.items():
                rec["dims"][name][val] += 1
        elif label == "POSITIVE":
            rec["pos"] += 1
            if cat["key"] != "other":
                st = strengths[cat["key"]]
                st["cat"] = cat
                st["n"] += 1
                if len(st["examples"]) < 2:
                    st["examples"].append(_shorten(text, 200))
        else:
            rec["neu"] += 1
        if cust and label == "NEGATIVE":
            customers[cust]["neg"] += 1
            customers[cust]["issues"][cat["label"]] += 1
            if churn:
                customers[cust]["churn"] += 1
        if label == "NEGATIVE" and rec["examples"] and len(rec["examples"]) > 12:
            rec["examples"] = sorted(rec["examples"], key=lambda e: -e[0])[:6]

    total = len(items)
    pos, neu, neg = stats["sent"]["POSITIVE"], stats["sent"]["NEUTRAL"], stats["sent"]["NEGATIVE"]
    churn_items = [it for it in items if it["churn_intent"]]
    nss = round(_pct(pos, total) - _pct(neg, total), 1)

    # ---- 4. KPIs
    kpis = {
        "total": total, "positive": pos, "neutral": neu, "negative": neg,
        "positive_pct": _pct(pos, total), "neutral_pct": _pct(neu, total), "negative_pct": _pct(neg, total), "nss": nss,
        "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None, "rating_scale": roles.get("rating_max") if ratings else None,
        "churn_intent_count": len(churn_items), "churn_intent_pct": _pct(len(churn_items), total),
        "critical_count": stats["sev"]["CRITICAL"], "high_count": stats["sev"]["HIGH"],
        "unique_customers": len({it["customer_ref"] for it in items if it["customer_ref"]}) or None,
        "customers_at_risk": sum(1 for c in customers.values() if c["churn"]) if ci is not None else None,
        "repeat_complainers": sum(1 for c in customers.values() if c["neg"] >= 2) if ci is not None else None,
    }

    # ---- 5. trend
    trend_block = {"granularity": None, "points": [], "change": None}
    if parsed_dates:
        lo, hi = min(parsed_dates), max(parsed_dates)
        span = (hi - lo).days
        gran = "day" if span <= 45 else "week" if span <= 400 else "month"
        for d, lab in dated:
            trend[_bucket(d, gran)][lab] += 1
        points = []
        for key in sorted(trend)[-60:]:
            c = trend[key]
            n = sum(c.values())
            points.append({"period": key, "positive": c["POSITIVE"], "neutral": c["NEUTRAL"], "negative": c["NEGATIVE"],
                           "total": n, "nss": round(_pct(c["POSITIVE"], n) - _pct(c["NEGATIVE"], n), 1)})
        trend_block = {"granularity": gran, "points": points, "change": None}
        if span >= 60:
            cut1, cut0 = hi.toordinal() - 29, hi.toordinal() - 59
            recent = [lab for d, lab in dated if d.toordinal() >= cut1]
            prev = [lab for d, lab in dated if cut0 <= d.toordinal() < cut1]
            if len(recent) >= 20 and len(prev) >= 20:
                r_neg, p_neg = _pct(recent.count("NEGATIVE"), len(recent)), _pct(prev.count("NEGATIVE"), len(prev))
                trend_block["change"] = {"recent_negative_pct": r_neg, "previous_negative_pct": p_neg, "delta": round(r_neg - p_neg, 1)}

    # ---- 6. issues with solutions
    raw_scores = {k: v["neg"] + 3 * v["churn"] + 2 * v["crit"] + v["high"] for k, v in issues.items() if v["neg"]}
    top_raw = max(raw_scores.values()) if raw_scores else 1
    dim_by_name = {names[j]: j for j in dim_idx}
    issue_list = []
    for key, v in issues.items():
        if not v["neg"]:
            continue
        cat = v["cat"]
        score = round(100 * raw_scores[key] / top_raw)
        priority_label = "Immediate" if score >= 70 else "High" if score >= 40 else "Medium" if score >= 15 else "Monitor"
        hotspot = None  # a segment that holds far more of this issue than its normal share of all feedback
        for dname, counter in v["dims"].items():
            j = dim_by_name.get(dname)
            if j is None or len(dim_stats[j]) < 2:
                continue
            val, n = counter.most_common(1)[0]
            share = _pct(n, v["neg"])
            overall = _pct(sum(dim_stats[j].get(val, {}).values()), total)
            if n >= 3 and share >= 35 and overall > 0 and share / overall >= 1.25 and (hotspot is None or share > hotspot["share_pct"]):
                hotspot = {"dimension": dname, "value": val, "share_pct": share, "overall_share_pct": overall}
        examples = [{"text": _shorten(t), "severity": sv, "churn": ch, "customer": cu}
                    for _, _, t, sv, ch, cu in sorted(v["examples"], key=lambda e: -e[0])[:3]]
        sol = dict(cat["solution"])
        sol["expected_impact"] = (f"Fixing this addresses {_pct(v['neg'], neg)}% of all negative feedback"
                                  + (f" and {v['churn']} comment{'s' if v['churn'] != 1 else ''} that mention leaving." if v["churn"] else "."))
        issue_list.append({
            "key": key, "label": cat["label"], "owner": cat["owner"], "count": v["neg"] + v["pos"] + v["neu"], "negative": v["neg"],
            "positive": v["pos"], "neutral": v["neu"], "negative_pct": _pct(v["neg"], v["neg"] + v["pos"] + v["neu"]),
            "share_of_negative_pct": _pct(v["neg"], neg), "churn_intent": v["churn"], "critical": v["crit"], "high": v["high"],
            "priority_score": score, "priority": priority_label, "keywords": [w for w, _ in v["kw"].most_common(6)],
            "hotspot": hotspot, "examples": examples, "solution": sol,
        })
    issue_list.sort(key=lambda i: (-i["priority_score"], -i["negative"]))
    for rank, it in enumerate(issue_list, 1):
        it["rank"] = rank

    strengths_list = [{"key": k, "label": s["cat"]["label"], "count": s["n"], "share_pct": _pct(s["n"], pos), "examples": s["examples"]}
                      for k, s in sorted(strengths.items(), key=lambda kv: -kv[1]["n"])[:6]]

    # ---- 7. churn block
    by_issue = Counter(it["issue_label"] for it in churn_items)
    churn_examples = [{"text": _shorten(it["text"]), "issue": it["issue_label"], "severity": it["severity"], "customer": it["customer_ref"], "signal": it["churn_signal"]}
                      for it in sorted(churn_items, key=lambda x: -x["priority"])[:8]]
    at_risk = []
    if ci is not None:
        ranked = sorted(((c, v) for c, v in customers.items() if v["churn"]), key=lambda cv: (-cv[1]["churn"], -cv[1]["neg"]))[:10]
        at_risk = [{"customer": c, "churn_mentions": v["churn"], "negative_mentions": v["neg"], "top_issue": v["issues"].most_common(1)[0][0]} for c, v in ranked]
    drivers = [{"issue": k, "count": n, "share_pct": _pct(n, len(churn_items))} for k, n in by_issue.most_common(6)]
    retention = [{"driver": d["issue"],
                  "action": f"Contact customers who raised '{d['issue'].lower()}' within 48 hours, acknowledge the problem, share the fix timeline and offer a goodwill credit. Assign a retention specialist to each."}
                 for d in drivers[:3]]
    churn_block = {"count": len(churn_items), "pct": kpis["churn_intent_pct"], "drivers": drivers, "examples": churn_examples,
                   "at_risk_customers": at_risk, "retention_actions": retention}

    # ---- 8. segments
    dimensions = []
    for j in dim_idx:
        rows_ = []
        for val, c in dim_stats[j].items():
            n = sum(c.values())
            rows_.append({"value": val, "total": n, "positive": c["POSITIVE"], "neutral": c["NEUTRAL"], "negative": c["NEGATIVE"],
                          "negative_pct": _pct(c["NEGATIVE"], n), "nss": round(_pct(c["POSITIVE"], n) - _pct(c["NEGATIVE"], n), 1)})
        rows_.sort(key=lambda r: -r["total"])
        rows_ = rows_[:10]
        eligible = [r for r in rows_ if r["total"] >= max(5, int(0.02 * total))]
        worst = max(eligible, key=lambda r: r["negative_pct"]) if len(eligible) >= 2 else None
        dimensions.append({"name": names[j], "values": rows_, "worst": worst["value"] if worst else None})

    keywords = {"negative_words": top_terms(neg_words, 20), "negative_phrases": top_terms(neg_bigrams, 12, 3),
                "positive_words": top_terms(pos_words, 15), "positive_phrases": top_terms(pos_bigrams, 8, 3)}

    warnings = []
    avg_len = sum(len(it["text"]) for it in items) / total
    if total >= 20 and _pct(neu, total) >= 95:
        warnings.append("Almost every comment is neutral. This file may not contain customer opinions, or the wrong column was chosen as the feedback text.")
    if avg_len < 15:
        warnings.append(f"The selected feedback column has very short texts (average {avg_len:.0f} characters). Check that it is the right column.")

    meta = {
        "warnings": warnings,
        "rows_in_file": len(body), "rows_analysed": total, "skipped": skipped, "truncated": truncated,
        "filename": filename, "format": table["format"], "delimiter": table["delimiter"],
        "columns": {"text": names[ti], "date": names[di] if di is not None else None, "rating": names[ri] if ri is not None else None,
                    "customer": names[ci] if ci is not None else None, "dimensions": [names[j] for j in dim_idx]},
        "date_from": min(parsed_dates).isoformat() if parsed_dates else None, "date_to": max(parsed_dates).isoformat() if parsed_dates else None,
        "industry": {"key": industry, "label": pack["label"], "detected": detected is not None, "confidence": detected["confidence"] if detected else "chosen"},
    }
    summary = {
        "meta": meta, "kpis": kpis,
        "sentiment_distribution": [{"label": k, "count": stats["sent"][k], "pct": _pct(stats["sent"][k], total)} for k in ("POSITIVE", "NEUTRAL", "NEGATIVE")],
        "emotion_distribution": [{"emotion": e, "count": n, "pct": _pct(n, total)} for e, n in stats["emo"].most_common(8)],
        "severity_distribution": [{"severity": s, "count": stats["sev"][s]} for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")],
        "trend": trend_block, "issues": issue_list, "strengths": strengths_list, "churn": churn_block, "dimensions": dimensions, "keywords": keywords,
    }
    summary["executive_summary"] = build_executive_summary(summary)
    summary["action_plan"] = build_action_plan(summary)
    return {"items": items, "summary": summary, "meta": meta}


# --------------------------------------------------------------------------------------- narrative
def _join(parts):
    parts = [p for p in parts if p]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1] if parts else ""


def build_executive_summary(s: dict) -> dict:
    k, meta, issues, churn = s["kpis"], s["meta"], s["issues"], s["churn"]
    where = f" from {meta['filename']}" if meta.get("filename") else ""
    period = f" between {meta['date_from']} and {meta['date_to']}" if meta.get("date_from") else ""
    top = issues[:3]
    top_names = [f"{i['label']} ({i['negative']} comments, {i['share_of_negative_pct']}% of negative feedback)" for i in top]
    covered = round(sum(i["share_of_negative_pct"] for i in top), 1)

    headline = f"{k['negative_pct']}% of customer feedback is negative"
    if top:
        headline += f"; {top[0]['label']} is the biggest problem"
    if k["churn_intent_count"]:
        headline += f", and {k['churn_intent_count']} customers say they may leave"
    headline += "."

    p1 = (f"We analysed {k['total']:,} customer comments{where}{period} for the {meta['industry']['label']} industry. "
          f"{k['positive_pct']}% are positive, {k['neutral_pct']}% neutral and {k['negative_pct']}% negative, a net sentiment score of {k['nss']:+}.")
    ch = s["trend"].get("change")
    if ch:
        direction = "rose" if ch["delta"] > 0 else "fell" if ch["delta"] < 0 else "stayed flat"
        p1 += f" In the last 30 days negative feedback {direction} to {ch['recent_negative_pct']}% (from {ch['previous_negative_pct']}% in the previous 30 days)."
    paragraphs = [p1]
    if top:
        p2 = f"The main problems are {_join(top_names)}. Together they explain {covered}% of all negative feedback."
        hs = top[0].get("hotspot")
        if hs:
            p2 += f" {top[0]['label']} is concentrated in {hs['dimension']} = {hs['value']} ({hs['share_pct']}% of its complaints)."
        paragraphs.append(p2)
    if k["churn_intent_count"]:
        drivers = _join([d["issue"] for d in churn["drivers"][:3]])
        p3 = (f"{k['churn_intent_count']} comments ({k['churn_intent_pct']}% of all feedback) say the customer may cancel, switch or leave. "
              f"The main churn drivers are {drivers}.")
        if k.get("customers_at_risk"):
            p3 += f" {k['customers_at_risk']} identified customers are at risk and should be contacted first."
        paragraphs.append(p3)
    else:
        paragraphs.append("No comments in this file show a clear intention to leave, but negative themes should still be fixed before they turn into churn.")
    top_actions = [i["solution"]["actions"][0] for i in top if i["solution"]["actions"]]
    if churn["retention_actions"]:
        top_actions.append(churn["retention_actions"][0]["action"])
    return {"headline": headline, "paragraphs": paragraphs, "top_actions": top_actions}


def build_action_plan(s: dict) -> list:
    plan = []
    for i in s["issues"][:6]:
        sol = i["solution"]
        plan.append({"rank": i["rank"], "issue": i["label"], "priority": i["priority"], "owner": sol["owner"], "timeline": sol["timeline"],
                     "action": sol["actions"][0] if sol["actions"] else sol["summary"], "kpi": sol["kpi"], "impact": sol["expected_impact"]})
    return plan
