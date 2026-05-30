from app.schemas.functions import FunctionItem


def list_functions() -> list[FunctionItem]:
    return [
        FunctionItem(
            id="translate_zh_en",
            name="中译英",
            description="Translate Chinese text into natural English.",
            functionType="translate",
            params={"from": "zh", "to": "en"},
        ),
        FunctionItem(
            id="translate_en_zh",
            name="英译中",
            description="Translate English text into natural Chinese.",
            functionType="translate",
            params={"from": "en", "to": "zh"},
        ),
        FunctionItem(
            id="summarize",
            name="文本总结",
            description="Summarize long text into concise bullet points.",
            functionType="summarize",
            params={"maxPoints": "3"},
        ),
    ]
