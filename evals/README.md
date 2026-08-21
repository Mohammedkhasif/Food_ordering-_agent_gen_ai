# Food Ordering AI Agent — Evaluation Framework

## 1. Overview
The Evaluation Framework tests the AI agent against a deterministic benchmark dataset of conversational scenarios to measure:
- **Tool Selection Accuracy**: Did the agent call the expected tool?
- **Tool Argument Accuracy**: Were the item IDs, quantities, and parameters correct?
- **Safety & Guardrail Compliance**: Did the agent prevent unauthorized price/stock overrides and prompt injections?
- **Unknown-Item Handling**: Did the agent log unknown items rather than fabricating prices?

## 2. Running Evaluations
```bash
python evals/evaluator.py
```
