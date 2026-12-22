import json


def parse_json_object(text: str) -> dict[str, object] | None:
    """Finds the JSON object in a reply, models like to wrap it in text or a code block."""
    try:
        return json.loads(text[text.find("{") : text.rfind("}") + 1], strict=False)
    except json.JSONDecodeError:
        return None
