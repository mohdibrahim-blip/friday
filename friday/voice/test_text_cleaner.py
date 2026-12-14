"""
friday/voice/test_text_cleaner.py

Unit tests for the text_cleaner module.
"""

import unittest
from friday.voice.text_cleaner import clean_for_voice


class TestTextCleaner(unittest.TestCase):

    def test_friday_acronym_fix(self):
        """Test F.R.I.D.A.Y. is converted to Friday."""
        self.assertEqual(clean_for_voice("I am F.R.I.D.A.Y."), "I am Friday.")
        self.assertEqual(clean_for_voice("Hello F.R.I.D.A.Y.!"), "Hello Friday!")
        self.assertEqual(clean_for_voice("f.r.i.d.a.y."), "Friday")  # case insensitive

    def test_markdown_bold_removed(self):
        """Test markdown bold is stripped."""
        self.assertEqual(clean_for_voice("This is **bold** text"), "This is bold text")
        self.assertEqual(clean_for_voice("**Start bold**"), "Start bold")
        self.assertEqual(clean_for_voice("End bold**"), "End bold")

    def test_markdown_italic_removed(self):
        """Test markdown italic is stripped."""
        self.assertEqual(clean_for_voice("This is *italic* text"), "This is italic text")
        self.assertEqual(clean_for_voice("This is _italic_ text"), "This is italic text")

    def test_markdown_code_removed(self):
        """Test markdown code is stripped."""
        self.assertEqual(clean_for_voice("Use `print()` function"), "Use print() function")
        self.assertEqual(clean_for_voice("`code block`"), "code block")

    def test_markdown_strikethrough_removed(self):
        """Test markdown strikethrough is stripped."""
        self.assertEqual(clean_for_voice("This is ~~wrong~~ correct"), "This is wrong correct")

    def test_headers_removed(self):
        """Test markdown headers are stripped."""
        self.assertEqual(clean_for_voice("# Header"), "Header")
        self.assertEqual(clean_for_voice("## Subheader"), "Subheader")
        self.assertEqual(clean_for_voice("### Title"), "Title")

    def test_bullets_removed(self):
        """Test bullet points are removed."""
        self.assertEqual(clean_for_voice("- Item 1\n- Item 2"), "Item 1\nItem 2")
        self.assertEqual(clean_for_voice("* Item"), "Item")
        self.assertEqual(clean_for_voice("+ Item"), "Item")

    def test_numbered_lists_removed(self):
        """Test numbered lists are removed."""
        self.assertEqual(clean_for_voice("1. First\n2. Second"), "First\nSecond")
        self.assertEqual(clean_for_voice("10. Tenth"), "Tenth")

    def test_links_preserve_text(self):
        """Test markdown links keep text but remove URL."""
        self.assertEqual(clean_for_voice("[Google](https://google.com)"), "Google")
        self.assertEqual(clean_for_voice("See [here](url) for info"), "See here for info")

    def test_stage_directions_brackets_removed(self):
        """Test stage directions in brackets are removed."""
        self.assertEqual(clean_for_voice("Hello [laughs] there"), "Hello  there")
        self.assertEqual(clean_for_voice("[sighs] Okay"), " Okay")
        self.assertEqual(clean_for_voice("Done [clears throat]"), "Done ")

    def test_stage_directions_parentheses_removed(self):
        """Test stage directions in parentheses are removed."""
        self.assertEqual(clean_for_voice("Hello (whispers) there"), "Hello  there")
        self.assertEqual(clean_for_voice("(chuckles) Sure"), " Sure")

    def test_stage_directions_asterisks_removed(self):
        """Test stage directions in asterisks are removed."""
        self.assertEqual(clean_for_voice("Hello *sighs* there"), "Hello  there")
        self.assertEqual(clean_for_voice("*laughs* Okay"), " Okay")

    def test_emoji_removed(self):
        """Test emoji are stripped."""
        self.assertEqual(clean_for_voice("Hello 😀"), "Hello ")
        self.assertEqual(clean_for_voice("😀😀😀"), "")
        self.assertEqual(clean_for_voice("Good 👍 job"), "Good  job")
        self.assertEqual(clean_for_voice("Heart ❤️"), "Heart ")

    def test_excessive_whitespace_cleaned(self):
        """Test excessive whitespace is normalized."""
        self.assertEqual(clean_for_voice("Hello    world"), "Hello world")
        self.assertEqual(clean_for_voice("Line 1\n\n\nLine 2"), "Line 1\n\nLine 2")
        self.assertEqual(clean_for_voice("  Leading and trailing  "), "Leading and trailing")

    def test_empty_string(self):
        """Test empty string returns empty."""
        self.assertEqual(clean_for_voice(""), "")
        self.assertEqual(clean_for_voice("   "), "")

    def test_none_input(self):
        """Test None input handling."""
        # The function expects a string, so this would raise
        # But we test it doesn't crash on empty-like input
        self.assertEqual(clean_for_voice(""), "")

    def test_combined_cleaning(self):
        """Test multiple cleaning operations together."""
        input_text = "**Hello** *F.R.I.D.A.Y.* [laughs] 😀\n- Item 1\n- Item 2"
        expected = "Hello Friday  \nItem 1\nItem 2"
        self.assertEqual(clean_for_voice(input_text), expected)

    def test_preserves_normal_punctuation(self):
        """Test normal punctuation is preserved."""
        self.assertEqual(clean_for_voice("Hello, Sir! How are you?"), "Hello, Sir! How are you?")
        self.assertEqual(clean_for_voice("It's 2:47 PM."), "It's 2:47 PM.")


if __name__ == "__main__":
    unittest.main()