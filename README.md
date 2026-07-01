# Earnings Call Fact Sheet Generator

This project analyzes an earnings call transcript and produces a structured JSON fact sheet that can be consumed by dashboards, screeners, or downstream analytics pipelines.

Rather than generating a simple text summary, the tool extracts structured information including discussion topics, topic-level sentiment, forward-looking guidance, risks, notable Q&A exchanges, and speaker information.

---

## Features

- Parses earnings call transcripts into speaker-based segments
- Detects major discussion topics, including:
  - Revenue
  - Margins
  - Costs
  - Customer Demand
  - Guidance
  - Risks
  - Q&A
- Performs lightweight rule-based sentiment analysis for each topic
- Extracts forward-looking guidance
- Identifies business risks mentioned during the call
- Captures key quotes with speaker attribution and segment IDs
- Produces structured JSON suitable for downstream applications

---

## Project Structure

```text
earnings-call-fact-sheet-generator/
│
├── analyze_transcript.py
├── README.md
├── requirements.txt
├── .gitignore
│
├── data/
│   └── sample_transcript.txt
│
└── outputs/
    └── fact_sheet.json
```

---

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd earnings-call-fact-sheet-generator
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Usage

Analyze a transcript:

```bash
python analyze_transcript.py data/sample_transcript.txt --ticker ACME --quarter "Q3 2026"
```

Specify a custom output location:

```bash
python analyze_transcript.py data/sample_transcript.txt \
    --ticker ACME \
    --quarter "Q3 2026" \
    --output outputs/acme_q3_2026_fact_sheet.json
```

---

## Example Output

```json
{
  "ticker": "ACME",
  "quarter": "Q3 2026",
  "topics": [
    {
      "name": "Revenue",
      "sentiment": "positive",
      "sentiment_score": 0.33,
      "summary": "Revenue grew 14% year over year this quarter, driven by strong enterprise customer demand and healthy renewal activity.",
      "key_quotes": [
        {
          "speaker": "CEO",
          "text": "Revenue grew 14% year over year this quarter...",
          "segment_id": "seg_002"
        }
      ]
    }
  ],
  "forward_guidance": [
    {
      "horizon": "next_quarter",
      "metric": "revenue",
      "direction": "up",
      "magnitude": "5-7%",
      "speaker": "CFO",
      "segment_id": "seg_005"
    }
  ],
  "risks_mentioned": [
    {
      "risk": "FX headwinds in EMEA and uncertainty in smaller customer budgets.",
      "severity": "moderate",
      "segment_id": "seg_006"
    }
  ],
  "qa_highlights": [],
  "speakers": [
    "CEO",
    "CFO",
    "Analyst",
    "Operator"
  ]
}
```

---

## Output Schema

The generated JSON contains the following sections:

| Field | Description |
|--------|-------------|
| `ticker` | Company ticker symbol |
| `quarter` | Earnings call quarter |
| `topics` | Topics discussed with summaries, sentiment, and key quotes |
| `forward_guidance` | Forward-looking guidance extracted from management |
| `risks_mentioned` | Risks and headwinds discussed during the call |
| `qa_highlights` | Notable analyst questions and management responses |
| `speakers` | Unique speakers identified in the transcript |
| `metadata` | Source file and transcript statistics |

---

## Example Console Output

```text
Earnings call fact sheet generated successfully.
Output saved to: outputs/fact_sheet.json
Topics detected: 7
Guidance items extracted: 3
Risks mentioned: 1
```

---

## Implementation Details

The project uses a lightweight rule-based NLP pipeline.

Key components include:

- Speaker segmentation using regular expressions
- Keyword-based topic classification
- Lexicon-based sentiment scoring
- Pattern matching for forward guidance
- Rule-based risk extraction
- Structured JSON generation

This approach keeps the project dependency-free while producing deterministic and easily explainable results.

---

## Future Improvements

Potential enhancements include:

- PDF transcript support
- Named Entity Recognition (NER)
- Financial sentiment lexicons
- LLM-assisted summarization
- Interactive web interface using Streamlit
- Export to CSV or Excel
- Confidence scoring for extracted information

---