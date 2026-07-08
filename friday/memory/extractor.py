from ollama import chat
import json


class MemoryExtractor:

    def extract(self, text):

        response = chat(
            model="qwen3:8b",
            messages=[
                {
                    "role": "system",
                    "content":
                    """
Extract important personal facts.

Return ONLY valid JSON.

Example

Input:
My favorite watch is Seiko GMT.

Output:

{
 "favorite_watch":"Seiko GMT"
}

If nothing important exists return

{}
                    """
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        )

        try:
            return json.loads(response["message"]["content"])

        except:

            return {}
        