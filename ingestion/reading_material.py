"""Parse Markdown reading materials into semantic chunks for the curriculum collection."""

import re
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """A single chunk of reading material content."""
    heading: str
    text: str
    concept_tags: list[str] = field(default_factory=list)


def extract_concept_tags(text: str) -> list[str]:
    """Extract concept keywords from chunk content based on common patterns."""
    tags = set()

    # Extract code keywords from inline code blocks
    inline_code = re.findall(r'`([^`]+)`', text)
    for code in inline_code:
        cleaned = code.strip().lower()
        # Keep meaningful identifiers, skip long expressions
        if len(cleaned) < 40 and not cleaned.startswith("http"):
            tags.add(cleaned)

    # Extract keywords from bold text
    bold = re.findall(r'\*\*([^*]+)\*\*', text)
    for b in bold:
        cleaned = b.strip().lower()
        if len(cleaned) < 50:
            tags.add(cleaned)

    return sorted(tags)[:20]  # Cap at 20 tags per chunk


def chunk_markdown(content: str) -> list[Chunk]:
    """Split Markdown reading material into chunks by ## headers.

    Each chunk includes its header and all content up to the next ## header.
    Code blocks are kept attached to their parent section.
    """
    # Split on ## headers (level 2), keeping the delimiter
    sections = re.split(r'^(## .+)$', content, flags=re.MULTILINE)

    chunks = []

    # Handle content before the first ## header (intro/preamble)
    if sections[0].strip():
        # Check if there's a # (h1) header
        h1_match = re.match(r'^# (.+)$', sections[0].strip(), re.MULTILINE)
        heading = h1_match.group(1) if h1_match else "Introduction"
        text = sections[0].strip()
        if text:
            chunks.append(Chunk(
                heading=heading,
                text=text,
                concept_tags=extract_concept_tags(text),
            ))

    # Process ## header + body pairs
    i = 1
    while i < len(sections):
        heading = sections[i].replace("## ", "").strip()
        body = sections[i + 1] if i + 1 < len(sections) else ""
        text = f"## {heading}\n{body}".strip()

        if text:
            chunks.append(Chunk(
                heading=heading,
                text=text,
                concept_tags=extract_concept_tags(text),
            ))
        i += 2

    return chunks
