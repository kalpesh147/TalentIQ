import re

import pymupdf # PyMuPDF

# A starter skills vocabulary. We'll grow this list over time, and later let
# the LLM extract skills it doesn't recognize here.
KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "react", "next.js", "vue", "angular", "node.js", "express", "django",
    "flask", "fastapi", "spring boot", "postgresql", "mysql", "mongodb",
    "redis", "docker", "kubernetes", "aws", "azure", "gcp", "git", "linux",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "opencv",
    "nlp", "machine learning", "deep learning", "data structures",
    "algorithms", "system design", "rest api", "graphql", "html", "css",
    "tailwind", "figma", "arduino", "raspberry pi", "iot", "solidity",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for skill in KNOWN_SKILLS:
        # Word-boundary match so "go" doesn't match inside "google".
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, lowered):
            found.append(skill)
    return found