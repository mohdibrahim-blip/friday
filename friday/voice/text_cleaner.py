"""
Text cleaner for FRIDAY's voice output.

Strips markdown, emoji, bullet points, stage directions,
and fixes "F.R.I.D.A.Y." to "Friday" for TTS.
"""
import re


def clean_for_voice(text: str) -> str:
    """
    Clean text for TTS output.

    Removes:
    - Markdown formatting (bold, italic, code, strikethrough, headers, links)
    - Bullet points and numbered lists (completely, no pauses)
    - Stage directions in brackets like [laughs], [clears throat] -> single space
    - Stage directions in parentheses or asterisks are NOT stripped
    - Emoji (including variation selectors and zero-width joiners) -> single space
    - "F.R.I.D.A.Y." -> "Friday" (consumes acronym's dot, keeps trailing !?.,;:)

    Normalizes whitespace (in order):
    1. Collapse runs of spaces/tabs to one space
    2. Trim spaces around newlines
    3. Collapse 3+ newlines to 2
    4. Strip leading/trailing whitespace
    """
    if text is None:
        return ""
    if not text:
        return text

    # 1. Fix F.R.I.D.A.Y. acronym before other cleaning
    # Consume the acronym's own trailing dot, keep any following punctuation !?.,;:
    def fix_friday(match):
        full = match.group(0)
        # Check if there's trailing punctuation beyond the acronym dots
        if full.endswith(('!', '?', ',', ';', ':')):
            return 'Friday' + full[-1]
        # If ends with . - consume it (it's the acronym's dot)
        if full.endswith('.'):
            return 'Friday'
        return 'Friday'

    text = re.sub(r'\b[Ff]\.[Rr]\.[Ii]\.[Dd]\.[Aa]\.[Yy]\.?[!?,;:]?', fix_friday, text)

    # 2. Remove markdown links but keep link text (must be before other markdown)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

    # 3. Remove markdown images
    text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', text)

    # 4. Remove markdown code blocks (preserve content)
    text = re.sub(r'```[\s\S]*?```', lambda m: m.group(0).replace('```', ''), text)

    # 5. Remove inline code backticks
    text = re.sub(r'`([^`]+)`', r'\1', text)

    # 6. Handle stage directions in BRACKETS only -> single space
    stage_keywords = r'(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause|chuckles?)'
    text = re.sub(rf'\s*\[[^\]]*{stage_keywords}[^\]]*\]\s*', ' ', text, flags=re.IGNORECASE)

    # 7. Remove bold/italic/strikethrough markdown
    text = re.sub(r'\*\*\*([^*]+)\*\*\*', r'\1', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    # Handle trailing ** without opening (e.g., "End bold**")
    text = re.sub(r'([^*\s]+)\*\*$', r'\1', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)
    text = re.sub(r'___([^_]+)___', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)
    text = re.sub(r'(?<!_)_([^_]+)_(?!_)', r'\1', text)
    text = re.sub(r'~~([^~]+)~~', r'\1', text)

    # 8. Remove headers
    text = re.sub(r'^\s*#{1,6}\s*', '', text, flags=re.MULTILINE)

    # 9. Remove bullet points and numbered lists COMPLETELY (no pauses)
    text = re.sub(r'(?m)^\s*[-*+]\s+', '', text)
    text = re.sub(r'(?m)^\s*\d+\.\s+', '', text)

    # 10. Remove emoji (including variation selectors and zero-width joiners) -> single space
    emoji_pattern = re.compile(
        r'[\U0001F600-\U0001F64F'  # emoticons
        r'\U0001F300-\U0001F5FF'  # symbols & pictographs
        r'\U0001F680-\U0001F6FF'  # transport & map symbols
        r'\U0001F1E0-\U0001F1FF'  # flags
        r'\U00002600-\U000026FF'  # misc symbols
        r'\U00002700-\U000027BF'  # dingbats
        r'\U0001F900-\U0001F9FF'  # supplemental symbols
        r'\U0001FA70-\U0001FAFF'  # symbols and pictographs extended-A
        r'\U0000FE00-\U0000FE0F'  # variation selectors
        r'\U0001F3FB-\U0001F3FF'  # skin tone modifiers
        r'‍'  # zero-width joiner
        r']+',
        flags=re.UNICODE
    )
    text = emoji_pattern.sub(' ', text)

    # 11. Normalize whitespace (in specified order)
    # 11a. Collapse runs of spaces/tabs to one space (NOT newlines)
    text = re.sub(r'[ \t]+', ' ', text)
    # 11b. Trim spaces around newlines
    text = re.sub(r' *\n *', '\n', text)
    # 11c. Collapse 3+ newlines to 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    # 11d. Strip leading/trailing whitespace
    text = text.strip()

    return text