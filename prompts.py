from typing import List, Dict

CATEGORIES = ("Work", "Personal", "Spam")

DEFAULT_ZERO_SHOT_EMAIL = "Don't forget the team meeting at 2 PM. Please bring your project updates."
DEFAULT_FEW_SHOT_EMAIL = "Are you free for lunch this weekend?"

DEFAULT_FEW_SHOT_EXAMPLES: List[Dict[str, str]] = [
    {
        "email": "Dinner at 8 tonight? I’ll bring the wine.",
        "category": "Personal",
    },
    {
        "email": "You have won a free iPhone! Click here to claim your prize.",
        "category": "Spam",
    },
    {
        "email": "The Q2 financial report is due by end of day tomorrow.",
        "category": "Work",
    },
]

PRESET_SCENARIOS = [
    {
        "id": "zero_shot_default",
        "title": "Zero-Shot – Team Meeting",
        "technique": "zero-shot",
        "email": DEFAULT_ZERO_SHOT_EMAIL,
        "expected": "Work",
    },
    {
        "id": "few_shot_default",
        "title": "Few-Shot – Weekend Lunch",
        "technique": "few-shot",
        "email": DEFAULT_FEW_SHOT_EMAIL,
        "expected": "Personal",
    },
    {
        "id": "edge_case_ambiguous",
        "title": "Edge Case – Ambiguous Invite",
        "technique": "few-shot",
        "email": "Hey, can we catch up over coffee at 4 PM to talk about the pitch deck?",
        "expected": "Work",
    },
    {
        "id": "spam_promo",
        "title": "Spam – Urgent Prize Offer",
        "technique": "zero-shot",
        "email": "CONGRATULATIONS! Claim your $1000 gift card now before it expires!",
        "expected": "Spam",
    },
]

TECHNIQUE_NOTES = {
    "zero_shot": {
        "why_it_works": "Simple, flexible, and useful when no labeled examples are available. Relies on model's general knowledge.",
        "observation": "Zero-shot may struggle with edge cases (e.g., ambiguous wording).",
    },
    "few_shot": {
        "why_it_works": "Gives structure + examples to help the model infer task logic. Better for specific labels or domains.",
        "observation": "Few-shot helps the model learn context + expected format. Examples should be short, relevant, and diverse.",
    },
}


def build_zero_shot_prompt(email: str) -> str:
    cleaned = email.strip().strip('"')
    return (
        "Classify the following email as Work, Personal, or Spam:\n\n"
        f'"{cleaned}"'
    )


def build_few_shot_prompt(
    email: str, examples: List[Dict[str, str]] | None = None
) -> str:
    shot_list = examples if examples is not None else DEFAULT_FEW_SHOT_EXAMPLES
    lines = [
        "Classify each email into one of the following categories: Work, Personal, or Spam.",
        "",
    ]
    for item in shot_list:
        ex_email = item["email"].strip().strip('"')
        ex_cat = item["category"].strip()
        lines.append(f'Email: "{ex_email}"')
        lines.append(f"Category: {ex_cat}")
        lines.append("")
    cleaned = email.strip().strip('"')
    lines.append(f'Email: "{cleaned}"')
    lines.append("Category:")
    return "\n".join(lines)
