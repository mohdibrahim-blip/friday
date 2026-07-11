from deep_translator import GoogleTranslator


class TranslatorService:

    def translate(self, text, source_lang, target_lang):

        try:

            translated = GoogleTranslator(
                source=source_lang,
                target=target_lang
            ).translate(text)

            return True, translated

        except Exception as exc:

            return False, f"Translation failed: {exc}"
        