import re


def clean_text(text: str, page_number: int) -> str:

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove trailing page number
    text = re.sub(
        rf"\n\s*{page_number}\s*$",
        "",
        text
    )

    # Remove unnecessary horizontal whitespace
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()

JOIN_WORDS = set("""
problem information language landmarks specified contributions
throughout recognition independent representation correspond
compared importance modalities relevant movement representations
corresponding baseline consideration articulation accuracy
promising encouragement preparation artificial
""".split())


def fix_hyphens(text: str) -> str:

    def repair(match):

        left, right = match.groups()

        word = left + right

        if word.lower() in JOIN_WORDS:
            return word

        return left + "-" + right

    return re.sub(
        r"([A-Za-z]+)-\n([A-Za-z0-9]+)",
        repair,
        text
    )