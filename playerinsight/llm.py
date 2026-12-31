"""The only file that talks to the language model."""
from dataclasses import dataclass

from openai import OpenAI, OpenAIError
from pydantic import BaseModel

from .config import Settings


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class LLMError(RuntimeError):
    """A readable error for any failed model call."""


def _messages(instructions: str, prompt: str) -> list[dict]:
    return [{"role": "system", "content": instructions},
            {"role": "user", "content": prompt}]


@dataclass
class LLMReply:
    text: str
    is_demo: bool


class LLMClient:
    def __init__(self, settings: Settings, client=None):
        self.settings = settings
        self._client = client
        if client is None and not settings.demo_mode:
            url = GEMINI_URL if settings.provider == "gemini" else None
            self._client = OpenAI(
                api_key=settings.api_key, base_url=url, timeout=180, max_retries=2)

    def generate(self, instructions: str, prompt: str) -> LLMReply:
        if not prompt.strip():
            raise ValueError("Prompt is empty.")
        if self.settings.demo_mode:
            return LLMReply("[DEMO] No API key set. This is not AI output.", True)
        if self.settings.provider == "gemini":
            try:
                reply = self._client.chat.completions.create(
                    model=self.settings.model, messages=_messages(instructions, prompt))
            except OpenAIError as error:
                raise LLMError(f"Gemini request failed: {type(error).__name__}") from error
            if not reply.choices or not reply.choices[0].message.content:
                raise LLMError("The model returned an empty reply.")
            return LLMReply(reply.choices[0].message.content, False)
        try:
            response = self._client.responses.create(
                model=self.settings.model, instructions=instructions, input=prompt
            )
        except OpenAIError as error:
            # Never swap in demo text here: a failure must look like a failure.
            raise LLMError(f"OpenAI request failed: {type(error).__name__}") from error
        if not response.output_text:
            raise LLMError("The model returned an empty reply.")
        return LLMReply(response.output_text, False)

    def extract(self, instructions: str, prompt: str, schema: type[BaseModel]):
        """Ask for a reply that must match the given structure (live mode only)."""
        if self.settings.provider == "gemini":
            try:
                reply = self._client.chat.completions.parse(
                    model=self.settings.model,
                    messages=_messages(instructions, prompt),
                    response_format=schema,
                )
            except (OpenAIError, ValueError) as error:
                raise LLMError(f"Gemini request failed: {type(error).__name__}") from error
            if not reply.choices or reply.choices[0].message.parsed is None:
                raise LLMError("The model did not return a usable reply.")
            return reply.choices[0].message.parsed
        try:
            response = self._client.responses.parse(
                model=self.settings.model,
                instructions=instructions,
                input=prompt,
                text_format=schema,
            )
        except (OpenAIError, ValueError) as error:  # ValueError: malformed reply
            raise LLMError(f"OpenAI request failed: {type(error).__name__}") from error
        if response.output_parsed is None:
            raise LLMError("The model did not return usable insights.")
        return response.output_parsed
