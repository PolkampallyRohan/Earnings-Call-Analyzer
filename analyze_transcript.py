import argparse
import json
import os
import re
from collections import defaultdict


TOPIC_KEYWORDS = {
    "Revenue": ["revenue", "sales", "top line", "growth", "bookings"],
    "Margins": ["margin", "gross margin", "operating margin", "profitability"],
    "Costs": ["cost", "expense", "opex", "spending", "efficiency"],
    "Demand": ["demand", "customers", "pipeline", "retention", "churn"],
    "Guidance": ["guidance", "outlook", "expect", "forecast", "next quarter", "full year"],
    "Risks": ["risk", "headwind", "uncertainty", "pressure", "challenge", "slowdown"],
    "Q&A": ["question", "answer", "analyst", "operator"],
}

POSITIVE_WORDS = [
    "growth", "strong", "improved", "increase", "expanded", "record",
    "ahead", "better", "profit", "grew", "strength", "healthy", "expansion", "above","positive", "accelerated", "healthy"
]

NEGATIVE_WORDS = [
    "decline", "decrease", "headwind", "risk", "slowdown",
    "weak", "challenge", "loss", "uncertain", "lower", "softness"
]

RISK_KEYWORDS = [
    "risk", "headwind", "uncertainty", "inflation", "fx", "foreign exchange",
    "supply chain", "competition", "regulatory", "slowdown", "pressure"
]

GUIDANCE_PATTERNS = [
    r"(expect|forecast|project|anticipate|guide|outlook).{0,80}",
    r"(next quarter|full year|next year|coming quarter).{0,100}",
    r"(increase|decrease|grow|decline|up|down).{0,40}(\d+%|\d+\s?-\s?\d+%)"
]


def read_transcript(path):
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def split_into_segments(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    segments = []
    current_speaker = "Unknown"
    current_text = []

    speaker_pattern = re.compile(r"^([A-Z][A-Za-z\s\.\-]+):\s*(.*)$")

    for line in lines:
        match = speaker_pattern.match(line)
        if match:
            if current_text:
                segments.append({
                    "segment_id": f"seg_{len(segments) + 1:03d}",
                    "speaker": current_speaker,
                    "text": " ".join(current_text)
                })
            current_speaker = match.group(1).strip()
            current_text = [match.group(2).strip()]
        else:
            current_text.append(line)

    if current_text:
        segments.append({
            "segment_id": f"seg_{len(segments) + 1:03d}",
            "speaker": current_speaker,
            "text": " ".join(current_text)
        })

    return segments


def sentiment_for_text(text):
    lower = text.lower()
    pos = sum(1 for word in POSITIVE_WORDS if word in lower)
    neg = sum(1 for word in NEGATIVE_WORDS if word in lower)

    total = pos + neg
    if total == 0:
        return "neutral", 0.0

    score = round((pos - neg) / total, 2)

    if score > 0.25:
        label = "positive"
    elif score < -0.25:
        label = "negative"
    else:
        label = "mixed"

    return label, score


def detect_topics(segments):
    topic_segments = defaultdict(list)

    for segment in segments:
        lower = segment["text"].lower()

        for topic, keywords in TOPIC_KEYWORDS.items():
            if any(keyword in lower for keyword in keywords):
                topic_segments[topic].append(segment)

    topics = []

    for topic, matched_segments in topic_segments.items():
        combined_text = " ".join(seg["text"] for seg in matched_segments)
        sentiment, score = sentiment_for_text(combined_text)

        quotes = sorted(
            matched_segments,
            key=lambda seg: len(seg["text"]),
            reverse=True
        )[:2]

        topics.append({
            "name": topic,
            "sentiment": sentiment,
            "sentiment_score": score,
            "summary": summarize_topic(topic, combined_text),
            "key_quotes": [
                {
                    "speaker": quote["speaker"],
                    "text": shorten_text(quote["text"], 280),
                    "segment_id": quote["segment_id"]
                }
                for quote in quotes
            ]
        })

    return topics


def summarize_topic(topic, text):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    clean_sentences = [s.strip() for s in sentences if len(s.strip()) > 30]

    if not clean_sentences:
        return f"{topic} was mentioned, but there was not enough detail to generate a full summary."

    return shorten_text(clean_sentences[0], 300)


def extract_guidance(segments):
    guidance = []

    forward_terms = [
        "expect", "forecast", "project", "anticipate", "guide", "outlook",
        "next quarter", "coming quarter", "full year", "next year", "near term"
    ]

    historical_terms = [
        "improved to", "grew", "up from", "last year", "this quarter"
    ]

    for segment in segments:
        lower = segment["text"].lower()

        has_forward_term = any(term in lower for term in forward_terms)
        is_mostly_historical = any(term in lower for term in historical_terms) and not any(
            term in lower for term in ["expect", "forecast", "project", "anticipate", "outlook"]
        )

        if has_forward_term and not is_mostly_historical:
            guidance.append({
                "horizon": infer_horizon(lower),
                "metric": infer_metric(lower),
                "direction": infer_direction(lower),
                "magnitude": extract_magnitude(segment["text"]),
                "speaker": segment["speaker"],
                "segment_id": segment["segment_id"],
                "text": shorten_text(segment["text"], 260)
            })

    return guidance[:8]


def extract_risks(segments):
    risks = []

    for segment in segments:
        lower = segment["text"].lower()

        if any(keyword in lower for keyword in RISK_KEYWORDS):
            risks.append({
                "risk": shorten_text(segment["text"], 180),
                "severity": infer_risk_severity(lower),
                "speaker": segment["speaker"],
                "segment_id": segment["segment_id"]
            })

    return risks[:10]


def extract_qa_highlights(segments):
    qa = []
    in_qa = False

    for segment in segments:
        text_lower = segment["text"].lower()
        speaker_lower = segment["speaker"].lower()

        if "question-and-answer" in text_lower or "q&a" in text_lower:
            in_qa = True
            continue

        if in_qa or "analyst" in speaker_lower:
            qa.append({
                "speaker": segment["speaker"],
                "text": shorten_text(segment["text"], 240),
                "segment_id": segment["segment_id"]
            })

    return qa[:8]


def infer_metric(text):
    if "revenue" in text or "sales" in text:
        return "revenue"
    if "margin" in text:
        return "margin"
    if "expense" in text or "cost" in text:
        return "expenses"
    if "earnings" in text or "eps" in text:
        return "earnings"
    return "unspecified"


def infer_direction(text):
    positive_terms = ["increase", "grow", "growth", "up", "higher", "improve"]
    negative_terms = ["decrease", "decline", "down", "lower", "pressure"]

    if any(term in text for term in positive_terms):
        return "up"
    if any(term in text for term in negative_terms):
        return "down"
    return "stable_or_unspecified"


def infer_horizon(text):
    if "next quarter" in text or "coming quarter" in text:
        return "next_quarter"
    if "full year" in text or "fiscal year" in text:
        return "full_year"
    if "next year" in text:
        return "next_year"
    return "unspecified"


def extract_magnitude(text):
    match = re.search(r"\d+\s?-\s?\d+%|\d+%", text)
    return match.group(0) if match else "unspecified"


def infer_risk_severity(text):
    high_terms = ["significant", "material", "severe", "major"]
    moderate_terms = ["pressure", "headwind", "uncertainty", "challenge"]

    if any(term in text for term in high_terms):
        return "high"
    if any(term in text for term in moderate_terms):
        return "moderate"
    return "low"


def shorten_text(text, max_length):
    text = " ".join(text.split())
    if len(text) <= max_length:
        return text
    return text[:max_length].rsplit(" ", 1)[0] + "..."


def build_fact_sheet(transcript_path, ticker=None, quarter=None):
    text = read_transcript(transcript_path)
    segments = split_into_segments(text)

    speakers = sorted(set(segment["speaker"] for segment in segments))

    fact_sheet = {
        "ticker": ticker or "UNKNOWN",
        "quarter": quarter or "UNKNOWN",
        "topics": detect_topics(segments),
        "forward_guidance": extract_guidance(segments),
        "risks_mentioned": extract_risks(segments),
        "qa_highlights": extract_qa_highlights(segments),
        "speakers": speakers,
        "metadata": {
            "source_file": os.path.basename(transcript_path),
            "segment_count": len(segments)
        }
    }

    return fact_sheet


def main():
    parser = argparse.ArgumentParser(description="Generate a structured earnings call fact sheet.")
    parser.add_argument("transcript", help="Path to transcript .txt file")
    parser.add_argument("--ticker", default=None, help="Optional ticker symbol")
    parser.add_argument("--quarter", default=None, help="Optional quarter label")
    parser.add_argument("--output", default="outputs/fact_sheet.json", help="Output JSON path")

    args = parser.parse_args()

    fact_sheet = build_fact_sheet(args.transcript, args.ticker, args.quarter)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(fact_sheet, file, indent=2)

    print("Earnings call fact sheet generated successfully.")
    print(f"Output saved to: {args.output}")
    print(f"Topics detected: {len(fact_sheet['topics'])}")
    print(f"Guidance items extracted: {len(fact_sheet['forward_guidance'])}")
    print(f"Risks mentioned: {len(fact_sheet['risks_mentioned'])}")


if __name__ == "__main__":
    main()