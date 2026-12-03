import os
import re
from typing import Dict, List, Optional

from openai import OpenAI

from prompts import (
    CATEGORIES,
    TECHNIQUE_NOTES,
    build_few_shot_prompt,
    build_zero_shot_prompt,
)

WORK_KEYWORDS = {
    "meeting",
    "project",
    "report",
    "q1",
    "q2",
    "q3",
    "q4",
    "financial",
    "deadline",
    "client",
    "update",
    "updates",
    "deck",
    "pitch",
    "invoice",
    "sprint",
    "standup",
    "agenda",
    "office",
    "team",
    "manager",
    "review",
    "deliverable",
    "contract",
}

PERSONAL_KEYWORDS = {
    "dinner",
    "lunch",
    "weekend",
    "wine",
    "party",
    "birthday",
    "family",
    "friend",
    "mom",
    "dad",
    "vacation",
    "movie",
    "coffee",
    "tonight",
    "hangout",
    "gym",
    "home",
}

SPAM_KEYWORDS = {
    "won",
    "win",
    "free",
    "prize",
    "claim",
    "click",
    "gift",
    "congratulations",
    "urgent",
    "lottery",
    "crypto",
    "winner",
    "offer",
    "expire",
    "expires",
    "limited",
    "discount",
    "cash",
    "iphone",
}


def normalize_category(raw_text: str) -> str:
    lowered = raw_text.strip().lower()
    for category in CATEGORIES:
        if re.search(rf"\b{category.lower()}\b", lowered):
            return category
    return "Unknown"


def mock_classify(email: str, technique: str) -> Dict[str, object]:
    tokens = set(re.findall(r"[a-z0-9]+", email.lower()))
    scores = {
        "Spam": len(tokens & SPAM_KEYWORDS) * 2,
        "Work": len(tokens & WORK_KEYWORDS),
        "Personal": len(tokens & PERSONAL_KEYWORDS),
    }

    if technique == "few-shot" and scores["Work"] > 0 and scores["Personal"] > 0:
        scores["Work"] += 1

    best_category = max(scores, key=lambda k: scores[k])
    if scores[best_category] == 0:
        best_category = "Personal" if "?" in email else "Work"

    total = sum(scores.values())
    confidence = round(scores[best_category] / total, 2) if total > 0 else 0.55

    return {
        "category": best_category,
        "raw_output": best_category,
        "confidence": confidence,
        "provider": "mock",
    }


def llm_classify(
    prompt: str,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, object]:
    resolved_url = base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
    resolved_key = api_key or os.getenv("LLM_API_KEY", "ollama")
    resolved_model = model or os.getenv("LLM_MODEL", "llama3.2")

    client = OpenAI(base_url=resolved_url, api_key=resolved_key)
    response = client.chat.completions.create(
        model=resolved_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=16,
    )
    raw_output = (response.choices[0].message.content or "").strip()
    return {
        "category": normalize_category(raw_output),
        "raw_output": raw_output,
        "confidence": None,
        "provider": f"llm ({resolved_model})",
    }


def classify_email(
    email: str,
    technique: str = "zero-shot",
    mode: str = "mock",
    examples: Optional[List[Dict[str, str]]] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, object]:
    if technique == "few-shot":
        prompt = build_few_shot_prompt(email, examples)
        note_key = "few_shot"
    else:
        prompt = build_zero_shot_prompt(email)
        note_key = "zero_shot"

    if mode == "llm":
        result = llm_classify(
            prompt=prompt,
            base_url=base_url,
            api_key=api_key,
            model=model,
        )
    else:
        result = mock_classify(email=email, technique=technique)

    return {
        "technique": technique,
        "email": email,
        "prompt": prompt,
        "category": result["category"],
        "raw_output": result["raw_output"],
        "confidence": result["confidence"],
        "provider": result["provider"],
        "notes": TECHNIQUE_NOTES[note_key],
    }
