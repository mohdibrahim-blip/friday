"""
friday/voice/text_cleaner.py

Text cleaning utilities for voice output.
Strips markdown, emoji, bullets, stage directions, and fixes "F.R.I.D.A.Y." to "Friday".
"""

import re


def clean_for_voice(text: str) -> str:
    """
    Clean text for voice output (TTS).

    Removes:
    - Markdown formatting (**, *, _, `, ~, #)
    - Bullet points and numbered lists
    - Emoji
    - Stage directions like [laughs], *sighs*, (whispers)
    - Fixes "F.R.I.D.A.Y." to "Friday"
    - Excessive whitespace
    """
    if not text:
        return text

    # Fix F.R.I.D.A.Y. to Friday (case insensitive, with or without dots)
    text = re.sub(r'F\.R\.I\.D\.A\.Y\.', 'Friday', text, flags=re.IGNORECASE)
    text = re.sub(r'\bFRIDAY\b', 'Friday', text)  # Ensure consistent capitalization (word boundary)

    # Remove markdown formatting
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # **bold**
    text = re.sub(r'__(.+?)__', r'\1', text)      # __bold__
    text = re.sub(r'\*(.+?)\*', r'\1', text)      # *italic*
    text = re.sub(r'_(.+?)_', r'\1', text)        # _italic_
    text = re.sub(r'`([^`]+?)`', r'\1', text)     # `code` - don't match empty
    text = re.sub(r'~~(.+?)~~', r'\1', text)      # ~~strikethrough~~

    # Remove headers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)

    # Remove bullet points and numbered lists at start of lines
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)

    # Remove markdown links but keep the text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

    # Remove stage directions in brackets, parentheses, or asterisks
    # [laughs], *sighs*, (whispers), [clears throat], etc.
    # Match the whole pattern including surrounding whitespace - replace with single space
    text = re.sub(r'\s*\[[^\]]*(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^\]]*\]\s*', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*\([^)]*(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^)]*\)\s*', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*\*[^*]*?(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^*]*\*\s*', ' ', text, flags=re.IGNORECASE)

    # Remove any remaining stage direction patterns (brackets, parens, asterisks)
    # But be careful to preserve content - only remove if they look like stage directions
    # Replace with single space to avoid word concatenation
    text = re.sub(r'\s*\[.*?\]\s*', ' ', text)  # [anything] with surrounding space
    text = re.sub(r'\s*\(.*?\)\s*', ' ', text)  # (anything) with surrounding space
    text = re.sub(r'\s*\*.*?\*\s*', ' ', text)  # *anything* with surrounding space

    # Remove emoji (Unicode ranges for common emoji) - replace with empty string
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002700-\U000027BF"  # dingbats
        "\U00002600-\U000026FF"  # miscellaneous symbols
        "\U0001F900-\U0001F9FF"  # supplemental symbols and pictographs
        "\U0001FA70-\U0001FAFF"  # symbols and pictographs extended-A
        "]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub('', text)

    # Clean up excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)  # Max 2 newlines
    text = re.sub(r'[ \t]{2,}', ' ', text)  # Multiple spaces/tabs to single space
    text = text.strip()

    return text


def clean_for_voice_legacy(text: str) -> str:
    """
    Legacy version - simpler cleaning for backward compatibility.
    """
    if not text:
        return text

    # Fix F.R.I.D.A.Y.
    text = re.sub(r'F\.R\.I\.D\.A\.Y\.', 'Friday', text, flags=re.IGNORECASE)

    # Remove markdown
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'_(.+?)_', r'\1', text)
    text = re.sub(r'`(.+?)`', r'\1', text)
    text = re.sub(r'~~(.+?)~~', r'\1', text)

    # Remove bullets and numbers
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)

    # Remove stage directions
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r'\(.*?\)', '', text)
    text = re.sub(r'\*.*?\*', '', text)

    # Remove emoji
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002700-\U000027BF"
        "\U00002600-\U000026FF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA70-\U0001FAFF"
        "]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub('', text)

    # Clean whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    text = text.strip()

    return text