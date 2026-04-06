import json
from typing import Any

from openai import AsyncOpenAI
from pydantic import BaseModel

from graphiti_core.llm_client.config import DEFAULT_MAX_TOKENS, LLMConfig, ModelSize
from graphiti_core.llm_client.openai_base_client import (
    DEFAULT_REASONING,
    DEFAULT_VERBOSITY,
    BaseOpenAIClient,
)
from graphiti_core.prompts.models import Message


class GraphitiGatewayResponsesClient(BaseOpenAIClient):
    def __init__(
        self,
        config: LLMConfig | None = None,
        cache: bool = False,
        client: Any = None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        reasoning: str = DEFAULT_REASONING,
        verbosity: str = DEFAULT_VERBOSITY,
    ) -> None:
        super().__init__(config, cache, max_tokens, reasoning, verbosity)

        if config is None:
            config = LLMConfig()

        if client is None:
            self.client = AsyncOpenAI(api_key=config.api_key, base_url=config.base_url)
        else:
            self.client = client

    async def _create_completion(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float | None,
        max_tokens: int,
        response_model: type[BaseModel] | None = None,
        reasoning: str | None = None,
        verbosity: str | None = None,
    ) -> Any:
        raise NotImplementedError("GraphitiGatewayResponsesClient uses responses API only.")

    async def _create_structured_completion(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float | None,
        max_tokens: int,
        response_model: type[BaseModel],
        reasoning: str | None = None,
        verbosity: str | None = None,
    ) -> Any:
        raise NotImplementedError("GraphitiGatewayResponsesClient uses responses API only.")

    def _messages_to_request(self, messages: list[Message]) -> tuple[str, str]:
        system_parts: list[str] = []
        input_parts: list[str] = []

        for message in messages:
            content = self._clean_input(message.content)
            if not content:
                continue
            if message.role == "system":
                system_parts.append(content)
                continue
            if message.role == "user":
                input_parts.append(content)
                continue
            input_parts.append(f"[{message.role}]\n{content}")

        instructions = "\n\n".join(part for part in system_parts if part).strip()
        if len(input_parts) == 1:
            input_text = input_parts[0]
        else:
            input_text = "\n\n".join(f"[user]\n{part}" for part in input_parts if part).strip()
        return instructions, input_text

    async def _generate_response(
        self,
        messages: list[Message],
        response_model: type[BaseModel] | None = None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        model_size: ModelSize = ModelSize.medium,
    ) -> tuple[dict[str, Any], int, int]:
        model = self._get_model_for_size(model_size)
        instructions, input_text = self._messages_to_request(messages)
        is_reasoning_model = (
            model.startswith("gpt-5") or model.startswith("o1") or model.startswith("o3")
        )

        request_kwargs: dict[str, Any] = {
            "model": model,
            "input": input_text,
            "max_output_tokens": max_tokens or self.max_tokens,
        }
        if instructions:
            request_kwargs["instructions"] = instructions

        temperature_value = self.temperature if not is_reasoning_model else None
        if temperature_value is not None:
            request_kwargs["temperature"] = temperature_value

        if response_model is not None:
            response = await self.client.responses.parse(
                **request_kwargs,
                text_format=response_model,
            )
            return self._handle_structured_response(response)

        response = await self.client.responses.create(**request_kwargs)
        input_tokens = getattr(getattr(response, "usage", None), "input_tokens", 0) or 0
        output_tokens = getattr(getattr(response, "usage", None), "output_tokens", 0) or 0
        response_text = str(getattr(response, "output_text", "") or "{}").strip()
        return json.loads(response_text), input_tokens, output_tokens
