from app.schemas.functions import FunctionItem


def list_functions() -> list[FunctionItem]:
    return [
        FunctionItem(
            id="translate_zh_en",
            name="中译英",
            description="将中文文本翻译成自然流畅的英文。",
            functionType="translate",
            params={"from": "zh", "to": "en"},
        ),
        FunctionItem(
            id="translate_en_zh",
            name="英译中",
            description="将英文文本翻译成自然流畅的中文。",
            functionType="translate",
            params={"from": "en", "to": "zh"},
        ),
        FunctionItem(
            id="summarize",
            name="文本总结",
            description="把长文本总结为简洁清晰的要点。",
            functionType="summarize",
            params={"maxPoints": "3"},
        ),
    ]
