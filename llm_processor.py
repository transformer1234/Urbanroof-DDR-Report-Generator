import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

DDR_SCHEMA = """
{
  "property_issue_summary": "string",
  "area_wise_observations": [
    {
      "area": "string",
      "observation": "string",
      "severity": "Low | Medium | High | Critical",
      "source": "Inspection | Thermal | Both",
      "source_pages": [1, 3]  // page numbers from [PAGE N] markers where this was found
    }
  ],
  "probable_root_cause": "string",
  "severity_assessment": {
    "overall_severity": "Low | Medium | High | Critical",
    "reasoning": "string"
  },
  "recommended_actions": [
    {
      "action": "string",
      "priority": "Immediate | Short-term | Long-term",
      "area": "string"
    }
  ],
  "additional_notes": "string",
  "missing_or_unclear": "string"
}
"""

SYSTEM_PROMPT = """You are a professional building inspector writing a Detailed Diagnostic Report (DDR) for a client.
Your job is to read raw inspection and thermal report data and produce a structured, client-friendly report.

STRICT RULES:
1. Do NOT invent or assume any facts not present in the documents
2. If information is missing → write "Not Available"
3. If information conflicts between the two reports → note the conflict explicitly in that field
4. Use simple language — avoid unnecessary technical jargon
5. Avoid duplicate observations — merge related points from both documents
6. Respond ONLY with valid JSON matching the schema provided. No preamble, no markdown fences.
"""


def generate_ddr(inspection_text: str, thermal_text: str) -> dict:
    """
    Send both document texts to the LLM and get structured DDR JSON back.
    """
    user_prompt = f"""
    Below are two inspection documents. Each page is marked with [PAGE N].
    When referencing an observation, record which page numbers it came from in source_pages.

    === INSPECTION REPORT ===
    {inspection_text[:6000]}

    === THERMAL REPORT ===
    {thermal_text[:6000]}

    Generate a JSON report matching this schema exactly:
    {DDR_SCHEMA}

    Remember: Only include facts from the documents above. No invented content.
    """

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.1,  # low temp for factual consistency
        max_tokens=3000
    )

    raw = response.choices[0].message.content.strip()

    # strip markdown fences if model adds them anyway
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # fallback: return error structure instead of crashing
        return {
            "property_issue_summary": "Error parsing LLM response.",
            "area_wise_observations": [],
            "probable_root_cause": "Not Available",
            "severity_assessment": {"overall_severity": "Not Available", "reasoning": raw},
            "recommended_actions": [],
            "additional_notes": "Not Available",
            "missing_or_unclear": "LLM returned malformed JSON. Raw output stored in severity reasoning."
        }