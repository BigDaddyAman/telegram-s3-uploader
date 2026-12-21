import re


def sanitize_filename(name: str) -> str:
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r"[^\w\-. ]", "_", name)
    name = name.encode("utf-8")[:180].decode("utf-8", errors="ignore")
    return name.strip(" .") or "file"
