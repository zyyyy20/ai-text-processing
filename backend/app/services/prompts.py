def build_messages(function_type: str, input_text: str, params: dict) -> list[dict[str, str]]:
    if function_type == "translate":
        direction = _direction_label(params["from"], params["to"])
        return [
            {
                "role": "system",
                "content": (
                    f"You are a professional translator. Translate {direction}. "
                    "Return only the translation, without explanations."
                ),
            },
            {"role": "user", "content": input_text},
        ]
    if function_type == "summarize":
        max_points = params["maxPoints"]
        return [
            {
                "role": "system",
                "content": (
                    f"Summarize the text into no more than {max_points} concise bullet points. "
                    "Keep key facts and avoid adding information not present in the source."
                ),
            },
            {"role": "user", "content": input_text},
        ]
    raise ValueError(f"Unsupported function type: {function_type}")


def _direction_label(source: str, target: str) -> str:
    labels = {"en": "English", "zh": "Chinese"}
    return f"{labels[source]} to {labels[target]}"
