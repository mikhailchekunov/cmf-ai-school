from claude_client import run_claude

SCHEMA_EXTRACT = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "text": {"type": "string"},
    },
    "required": ["title", "text"],
}


def _prompt_extract(url: str) -> str:
    return (
        f"Open the page at {url} using the WebFetch tool and extract the main article from it.\n"
        "Remove navigation, menus, ads, 'related articles' blocks, comments, and banner captions — "
        "keep only the substantive text of the article itself.\n"
        "Do not shorten or summarize — return the text in full, as clean readable text without "
        "HTML tags or markup clutter (subheadings can stay as plain text).\n"
        "Return the article's title and its full text."
    )


def extract_article(url: str, *, timeout: int = 300) -> dict:
    return run_claude(
        _prompt_extract(url),
        label="Агент 1",
        allowed_tools="WebFetch",
        schema=SCHEMA_EXTRACT,
        timeout=timeout,
    )


if __name__ == "__main__":
    url = "https://support.claude.com/en/articles/9015913-how-to-get-support"
    article = extract_article(url, timeout=90)
    print("Заголовок:", article["title"])
    print("Длина текста:", len(article["text"]), "символов")
    print(article["text"][:500])