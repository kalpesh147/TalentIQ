import re

import pymupdf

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
    "generative ai", "llm", "langchain", "rag", "prompt engineering",
    "hugging face", "open source",
    # Added: languages, mobile, DevOps, data and testing
    "sql", "php", "kotlin", "swift", "flutter", "android", "ci/cd",
    "jenkins", "terraform", "microservices", "selenium", "power bi",
    "tableau", "apache spark",
]

# Spelling variants are rewritten before matching, so each skill is stored
# under one canonical name.
TEXT_NORMALIZATIONS = [
    (r"\bgen[\s-]?ai\b", "generative ai"),
    (r"\bllms\b", "llm"),
    (r"\blarge language models?\b", "llm"),
    (r"\bretrieval[\s-]augmented generation\b", "rag"),
    (r"\bhuggingface\b", "hugging face"),
    (r"\bopen[\s-]source\b", "open source"),
    (r"\bprompt[\s-]engineering\b", "prompt engineering"),
    (r"\bnode[\s.]?js\b", "node.js"),
    (r"\bci[\s/-]?cd\b", "ci/cd"),
    (r"\bpower[\s-]?bi\b", "power bi"),
    (r"\bpy[\s-]?spark\b", "apache spark"),
    (r"\bmicroservice\b", "microservices"),
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    for pattern, replacement in TEXT_NORMALIZATIONS:
        lowered = re.sub(pattern, replacement, lowered)

    found = []
    for skill in KNOWN_SKILLS:
        # Lookarounds instead of \b, so "c++" and "c#" match, while "go" still
        # doesn't match inside "google" and "java" doesn't match "javascript".
        pattern = r"(?<![\w.+#])" + re.escape(skill) + r"(?![\w+#])"
        if re.search(pattern, lowered):
            found.append(skill)
    return found