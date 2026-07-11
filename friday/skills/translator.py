from __future__ import annotations

import re

from friday.skills.base import BaseSkill
from friday.services.translator_service import TranslatorService


LANGUAGE_CODES = {
    "english": "en",
    "spanish": "es",
    "french": "fr",
    "german": "de",
    "italian": "it",
    "portuguese": "pt",
    "russian": "ru",
    "chinese": "zh",
    "mandarin": "zh",
    "japanese": "ja",
    "korean": "ko",
    "arabic": "ar",
    "hindi": "hi",
    "bengali": "bn",
    "dutch": "nl",
    "turkish": "tr",
    "polish": "pl",
    "swedish": "sv",
    "greek": "el",
    "hebrew": "he",
    "vietnamese": "vi",
    "thai": "th",
    "indonesian": "id",
    "urdu": "ur",
    "punjabi": "pa",
    "tamil": "ta",
    "telugu": "te",
    "marathi": "mr",
    "gujarati": "gu",
    "ukrainian": "uk",
    "czech": "cs",
    "romanian": "ro",
    "hungarian": "hu",
    "finnish": "fi",
    "danish": "da",
    "norwegian": "no",
    "swahili": "sw",
    "filipino": "tl",
    "malay": "ms",
    "persian": "fa",
    "farsi": "fa",
}


class TranslatorSkill(BaseSkill):

    def __init__(self):
        self.service = TranslatorService()

    @property
    def name(self):
        return "translator"

    def execute(self, prompt):

        prompt = prompt.strip().lower()

        language = None

        # Detect target language
        for lang in LANGUAGE_CODES:

            if f" {lang}" in prompt or prompt.endswith(lang):
                language = lang
                break

        if language is None:
            return "Sir, I couldn't detect the target language."

        # -------------------------
        # Extract text to translate
        # -------------------------

        text = ""

        patterns = [

            rf"translate (.+?) (?:to|into) {language}",

            rf"how do we say (.+?) in {language}",

            rf"how to say (.+?) in {language}",

            rf"what is (.+?) in {language}",

            rf"what's (.+?) in {language}",

            rf"(.+?) in {language}",

        ]

        for pattern in patterns:

            match = re.search(pattern, prompt)

            if match:

                text = match.group(1).strip()

                break

        if not text:
            return "Sir, I couldn't detect the text to translate."

        success, result = self.service.translate(

            text,

            "en",

            LANGUAGE_CODES[language]

        )

        if not success:
            return result

        return f'Sir, "{text}" in {language.title()} is "{result}".'
    