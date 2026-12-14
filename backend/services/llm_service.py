
import json
import requests

from backend.config import settings
from backend.prompts.medical_prompts import (
    SYSTEM_PROMPT,
    SUMMARY_PROMPT,
    QUESTION_PROMPT,
    EXPLANATION_PROMPT
)


class OllamaService:

    def __init__(self):
        self.url = (
            f"{settings.ollama_base_url}/api/chat"
        )

    def generate(self, prompt: str) -> str:

        payload = {
            "model": settings.ollama_model,
            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": 1500
            }
        }

        try:
            response = requests.post(
                self.url,
                json=payload,
                timeout=settings.ollama_timeout
            )

            response.raise_for_status()

            result = response.json()

            return result["message"]["content"]

        except requests.RequestException as exc:
            raise RuntimeError(
                f"Ollama API error: {exc}"
            ) from exc

        except (KeyError, ValueError) as exc:
            raise RuntimeError(
                "Invalid response received from Ollama"
            ) from exc

    def summarize(self, report_text: str) -> dict:

        prompt = SUMMARY_PROMPT.format(
            report_text=report_text
        )

        raw = self.generate(prompt)

        return self.parse_json(raw)

    def answer_question(
        self,
        report_text: str,
        question: str
    ) -> dict:

        prompt = QUESTION_PROMPT.format(
            report_text=report_text,
            question=question
        )

        raw = self.generate(prompt)

        return self.parse_json(raw)

    def explain(self, report_text: str) -> str:

        prompt = EXPLANATION_PROMPT.format(
            report_text=report_text
        )

        return self.generate(prompt)

    @staticmethod
    def parse_json(raw: str) -> dict:

        try:
            result = json.loads(raw)

        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}")

            if start == -1 or end <= start:
                raise ValueError(
                    "LLM did not return valid JSON"
                )

            result = json.loads(raw[start:end + 1])

        if not isinstance(result, dict):
            raise ValueError(
                "Expected a JSON object from LLM"
            )

        return result


ollama_service = OllamaService()
