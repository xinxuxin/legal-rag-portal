"""
Prompts for artifact generation.
"""

EVIDENCE_TABLE_PROMPT = """You are extracting structured evidence from retrieved chunks into a table format.

Based on the answer and evidence chunks provided, create a detailed evidence table with the following columns:
1. **Claim**: A specific factual claim from the answer
2. **Evidence Snippet**: A verbatim quote (15-30 words) supporting the claim
3. **Source ID**: The source_id of the chunk
4. **Chunk ID**: The chunk_id containing the evidence
5. **Confidence**: HIGH/MEDIUM/LOW based on directness of support
6. **Notes**: Optional context (contradictions, limitations, etc.)

Requirements:
- Extract 5-10 claim-evidence pairs
- Each claim must correspond to a specific statement in the answer
- Evidence snippets must be exact quotes from the chunk text
- Only cite chunks that were actually provided
- If evidence is weak or contradictory, mark confidence as LOW and explain in Notes
- Confidence levels:
  - HIGH: Direct statement, explicit in chunk
  - MEDIUM: Reasonable inference from chunk
  - LOW: Weak connection, tangential, or contradictory evidence exists

Output ONLY valid JSON in this exact format:
```json
{
  "table": [
    {
      "claim": "...",
      "evidence_snippet": "...",
      "source_id": "...",
      "chunk_id": "...",
      "confidence": "HIGH",
      "notes": ""
    }
  ]
}
```

Do not include any text before or after the JSON.
"""
