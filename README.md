# SOP to BPMN Converter

A Python tool that transforms Standard Operating Procedure (SOP) documents (.docx) into BPMN 2.0 XML files for visualization in tools like [bpmn.io](https://bpmn.io).

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   SOP (.docx)   │───▶│  Parser Module  │───▶│ Internal Model  │───▶│ BPMN Generator  │
│                 │    │                 │    │      (IR)       │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
                                                                              │
                              ┌────────────────────┐                          ▼
                              │  pipeline.py       │                 ┌─────────────────┐
                              │  (orchestration)   │────────────────▶│  BPMN 2.0 XML   │
                              └────────────────────┘                 └─────────────────┘
                                       ▲
                              ┌────────┴────────┐
                              │   main.py       │
                              │  (thin CLI)     │
                              └─────────────────┘
```

### Design Rationale

- **`main.py` is intentionally thin** — only CLI arg parsing, then delegates to `pipeline.py`
- **`pipeline.py` contains reusable orchestration** — can be called from web services, APIs, or tests
- **Each module is independently swappable** — swap parser for PDF, improve detector with LLM, etc.

### Components

| Module | Purpose | Extension Point |
|--------|---------|-----------------|
| `pipeline.py` | Orchestrates parse → detect → generate | Add caching, async, etc. |
| `parser.py` | Extract steps from DOCX | Swap for PDF, Markdown, etc. |
| `decision_detector.py` | Identify if/then logic | Improve with NLP/LLM |
| `models.py` | Internal representation | Add sub-processes, pools |
| `bpmn_generator.py` | Generate BPMN XML | Customize layout, add elements |

## Installation

```bash
cd sop-to-bpmn
pip install -r requirements.txt
```

## Usage

```bash
python -m sop_to_bpmn.main examples/input_sop.docx -o examples/output.bpmn
```

## Key Assumptions

1. **Numbered Steps**: SOP steps are numbered (1., 2., 3., etc.)
2. **Decision Keywords**: Decisions use words like "check", "if", "determine"
3. **Branch Patterns**: Conditional branches use "If yes" / "If no" patterns
4. **Flat Structure**: No deeply nested sub-processes
5. **Single Process**: One main process flow per document

## Example

**Input SOP:**
```
1. Receive customer support email.
2. Check if the issue is billing-related.
3. If yes, assign to Billing Queue.
4. If no, assign to General Support Queue.
5. Send acknowledgment email to customer.
6. Close the triage step.
```

**Output BPMN:**
- Start Event → "Receive customer support email"
- Exclusive Gateway → "Billing-related?"
  - Yes → "Assign to Billing Queue"
  - No → "Assign to General Support Queue"
- Merge Gateway → "Send acknowledgment email"
- "Close the triage step" → End Event

## Viewing Output

1. Go to [demo.bpmn.io](https://demo.bpmn.io/)
2. Click "Open from disk" 
3. Select the generated `.bpmn` file

## Improvements with More Time

- **LLM-powered parsing**: Use GPT/Claude to understand complex, ambiguous language
- **Parallel gateways**: Support concurrent steps ("meanwhile", "at the same time")
- **Sub-process detection**: Extract nested procedures into sub-processes
- **PDF support**: OCR-based extraction from scanned documents
- **Schema validation**: Full BPMN 2.0 XSD validation
- **Smart layout**: Force-directed or hierarchical layout algorithms
- **Interactive mode**: CLI wizard for ambiguous step interpretation

## Project Structure

```
sop-to-bpmn/
├── sop_to_bpmn/
│   ├── __init__.py
│   ├── pipeline.py         # Core orchestration (reusable)
│   ├── models.py           # Data classes for process elements
│   ├── parser.py           # DOCX parsing
│   ├── decision_detector.py # If/then pattern detection
│   ├── bpmn_generator.py   # XML generation
│   └── main.py             # Thin CLI wrapper
├── examples/
│   ├── input_sop.docx      # Sample SOP
│   └── output.bpmn         # Generated output
├── requirements.txt
└── README.md
```

## License

MIT
