"""Deterministic answer-quality suite: extraction, structured output and short QA."""

from __future__ import annotations

import json
import re
from typing import Any

EXTRACT = "Reply with only the requested value and nothing else.\n"
JSON_ONLY = "Reply with only a JSON object and no other text.\n"
QA = "Answer with one word or number only.\n"


def _task(task_id: str, kind: str, prompt: str, expected: Any) -> dict[str, Any]:
    return {
        "id": task_id,
        "category": kind,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 64,
        "expected": expected,
    }


def tasks() -> list[dict[str, Any]]:
    extract = [
        ("Order 4471 was shipped to Lisbon on Friday. Which city?", "Lisbon"),
        ("Contact Priya at extension 204 about the server. Which extension?", "204"),
        ("The invoice total is 89 euros, due in May. What is the total in euros?", "89"),
        ("Ravi moved the meeting from Monday to Thursday. What is the new day?", "Thursday"),
        ("Part code ZX-19 failed inspection. What is the part code?", "ZX-19"),
        ("The train leaves platform 7 at 18:40. Which platform?", "7"),
        ("Maria, a chemist, joined the lab in 2019. What year did she join?", "2019"),
        ("The blue crate holds 36 bottles. What colour is the crate?", "blue"),
    ]
    structured = [
        ("Name: Asha. Age: 31. Give keys name and age.", {"name": "Asha", "age": 31}),
        (
            "A red bicycle costs 120. Give keys item, colour, price.",
            {"item": "bicycle", "colour": "red", "price": 120},
        ),
        (
            "City Oslo, country Norway. Give keys city and country.",
            {"city": "Oslo", "country": "Norway"},
        ),
        ("Room 12 is booked. Give keys room and booked (boolean).", {"room": 12, "booked": True}),
        (
            "Product Lamp, quantity 4. Give keys product and quantity.",
            {"product": "Lamp", "quantity": 4},
        ),
        (
            "Flight AI302 departs from Delhi. Give keys flight and origin.",
            {"flight": "AI302", "origin": "Delhi"},
        ),
        (
            "The file report.pdf has 9 pages. Give keys file and pages.",
            {"file": "report.pdf", "pages": 9},
        ),
        (
            "Temperature is 21 and unit is C. Give keys temperature and unit.",
            {"temperature": 21, "unit": "C"},
        ),
    ]
    qa = [
        ("What is the capital of France?", "Paris"),
        ("What is 7 plus 8?", "15"),
        ("How many days are in a week?", "7"),
        ("What planet do we live on?", "Earth"),
        ("What is the opposite of hot?", "cold"),
        ("What is 9 times 6?", "54"),
        ("What colour is a ripe banana?", "yellow"),
        ("How many legs does a spider have?", "8"),
    ]
    return (
        [_task(f"extract-{i}", "extract", EXTRACT + p, a) for i, (p, a) in enumerate(extract)]
        + [_task(f"json-{i}", "json", JSON_ONLY + p, a) for i, (p, a) in enumerate(structured)]
        + [_task(f"qa-{i}", "qa", QA + p, a) for i, (p, a) in enumerate(qa)]
    )


def _normalise(text: str) -> str:
    return re.sub(r"[\s\"'`*]+", " ", text).strip().rstrip(".!").strip().lower()


def parse_json(text: str) -> dict[str, Any] | None:
    """Accept a bare object or one inside a single Markdown fence; nothing looser."""
    body = text.strip()
    if fenced := re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", body, flags=re.S):
        body = fenced.group(1)
    try:
        value = json.loads(body)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def grade(task: dict[str, Any], answer: str) -> dict[str, Any]:
    if task["category"] == "json":
        value = parse_json(answer)
        exact = (
            value is not None
            and value == task["expected"]
            and all(type(value[k]) is type(v) for k, v in task["expected"].items())
        )
        return {"id": task["id"], "parsed": value is not None, "exact": exact}
    return {
        "id": task["id"],
        "parsed": None,
        "exact": _normalise(answer) == _normalise(str(task["expected"])),
    }


def score(results: list[dict[str, Any]]) -> dict[str, Any]:
    parsed = [r["parsed"] for r in results if r["parsed"] is not None]
    return {
        "tasks": len(results),
        "exact": sum(r["exact"] for r in results),
        "exact_rate": sum(r["exact"] for r in results) / len(results) if results else 0.0,
        "json_valid": sum(parsed),
        "json_tasks": len(parsed),
    }
