import re
import sys

text = "**Hello** *F.R.I.D.A.Y.* [laughs] 😀\n- Item 1\n- Item 2"

with open('debug_out.txt', 'w', encoding='utf-8') as f:
    f.write('INPUT: ' + repr(text) + '\n\n')

# STRIP
text = text.strip()
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After strip: ' + repr(text) + '\n')

# Markdown links
text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After links: ' + repr(text) + '\n')

# Markdown code
text = re.sub(r'`([^`]+?)`', r'\1', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After code: ' + repr(text) + '\n')

# Stage directions - brackets
PLACEHOLDER = '\x00SD\x00'
text = re.sub(
    r'\s*\[[^\]]*(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^\]]*\]\s*',
    PLACEHOLDER, text, flags=re.IGNORECASE
)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After stage brackets: ' + repr(text) + '\n')

# Stage directions - parentheses
text = re.sub(
    r'\s*\([^)]*(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^)]*\)\s*',
    PLACEHOLDER, text, flags=re.IGNORECASE
)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After stage parens: ' + repr(text) + '\n')

# Stage directions - asterisks
text = re.sub(
    r'\s*\*[^*]*?(?:laugh|sigh|gasp|cough|clears?\s+throat|whisper|chuckle|snort|yawn|pause)[^*]*\*\s*',
    PLACEHOLDER, text, flags=re.IGNORECASE
)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After stage asterisks: ' + repr(text) + '\n')

# Emoji
emoji_pattern = re.compile(
    r"[ \t]*"
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF"
    "\U0000FE00-\U0000FE0F"
    "]+"
    r"[ \t]*",
    flags=re.UNICODE
)
text = emoji_pattern.sub(PLACEHOLDER, text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After emoji: ' + repr(text) + '\n')

# Other markdown
text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
text = re.sub(r'__(.+?)__', r'\1', text)
text = re.sub(r'\*\*(.+?)\*\*$', r'\1', text)
text = re.sub(r'^\*\*(.+?)\*\*', r'\1', text)
text = re.sub(r'\*\*$', '', text)
text = re.sub(r'^\*\*', '', text)
text = re.sub(r'\*(.+?)\*', r'\1', text)
text = re.sub(r'_(.+?)_', r'\1', text)
text = re.sub(r'~~(.+?)~~', r'\1', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After markdown: ' + repr(text) + '\n')

# Headers
text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After headers: ' + repr(text) + '\n')

# Bullets and lists
text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After bullets: ' + repr(text) + '\n')

# F.R.I.D.A.Y.
def fix_friday_acronym(match):
    full_match = match.group(0)
    extra_punct = match.group(1)
    start_pos = match.start()
    end_pos = match.end()
    if extra_punct:
        return f'Friday{extra_punct}'
    after = text[end_pos:]
    before = text[:start_pos]
    at_sentence_end = (after == '' or after.isspace())
    has_content_before = bool(before.strip())
    if at_sentence_end and has_content_before:
        return 'Friday.'
    return 'Friday'

text = re.sub(r'F\.R\.I\.D\.A\.Y\.?([.!?]?)', fix_friday_acronym, text, flags=re.IGNORECASE)
text = re.sub(r'\bFRIDAY\b', 'Friday', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After F.R.I.D.A.Y.: ' + repr(text) + '\n')

# PAUSE replacement
text = text.replace(PLACEHOLDER, '\x00PAUSE\x00')
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After PAUSE replace: ' + repr(text) + '\n')

# Whitespace cleanup
text = re.sub(r'\n{3,}', '\n\n', text)
text = re.sub(r' {3,}', ' ', text)
text = re.sub(r'\t+', ' ', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After whitespace: ' + repr(text) + '\n')

# PAUSE to spaces
text = text.replace('\x00PAUSE\x00', '  ')
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After PAUSE to spaces: ' + repr(text) + '\n')

# Leading/trailing
text = re.sub(r'^  ', ' ', text)
text = re.sub(r' {2,}$', ' ', text)
with open('debug_out.txt', 'a', encoding='utf-8') as f:
    f.write('After leading/trailing: ' + repr(text) + '\n')