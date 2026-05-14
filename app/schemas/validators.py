def trim_text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Input should be a valid string.")
    return value.strip()
