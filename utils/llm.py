"""
Uses an LLM to generate a short brief for each job posting,
comparing it against the candidate's resume.
Falls back gracefully if no API key is set.
"""
import os
from typing import Optional


def generate_brief(job_title: str, company: str, description: str, resume_text: str) -> str:
    """Generate a 3-4 sentence brief for a job posting."""

    prompt = f"""You are a career assistant. Given the job posting and the candidate's resume below, 
write a concise 3-4 sentence brief covering:
1. What the role involves (1-2 sentences)
2. Key requirements
3. Why it might be a good fit for this candidate (or flag if it's not)

Job Title: {job_title}
Company: {company}
Job Description (excerpt):
{description[:3000]}

Candidate Resume (excerpt):
{resume_text[:2000]}

Brief:"""

    # Try Anthropic first
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key:
        return _call_anthropic(prompt, api_key)

    # Try OpenAI
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return _call_openai(prompt, api_key)

    # Fallback: simple extractive summary
    return _fallback_summary(description)


def _call_anthropic(prompt: str, api_key: str) -> str:
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text.strip()
    except Exception as e:
        return f"[Brief generation failed: {e}]"


def _call_openai(prompt: str, api_key: str) -> str:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[Brief generation failed: {e}]"


def _fallback_summary(description: str) -> str:
    """No LLM available — return first 300 chars of description."""
    clean = " ".join(description.split())
    return clean[:300] + ("..." if len(clean) > 300 else "")
