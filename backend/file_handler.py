
import os

LANGUAGES = {
    ".py": "Python",
    ".java": "Java",
    ".js": "JavaScript",
    ".c": "C",
    ".cpp": "C++",
    ".h": "C/C++ Header",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL"
}


def detect_language(filename):

    extension = os.path.splitext(filename)[1].lower()

    language = LANGUAGES.get(extension)

    if language is None:
        return "Unsupported"

    return language

def is_binary_file(content):

    if b"\x00" in content:
        return True

    try:
        content.decode("utf-8")
        return False

    except UnicodeDecodeError:
        return True
