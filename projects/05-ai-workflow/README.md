# 05 — AI Workflow with Validation Checks

Build AI-assisted workflows where AI output is validated before deployment.

## Purpose
Build AI-assisted workflows where AI output is validated before deployment.

## AI Model
- Simple rule-based classifier (based on keywords in status)
- Confidence score based on match quality

## Validation Checks
- Verify AI output against source data
- Check for inconsistencies (e.g., AI says 'delivered' but delivered_date is null)
- Confidence threshold: minimum 80% for auto-accept

## Output
- Final report with:
  - AI prediction
  - Confidence score
  - Validation result
  - Error log if checks fail

## Deploy
Run: python -m src.ai-workflow --config config.yaml

## Template
See templates/ai-workflow-template/.
