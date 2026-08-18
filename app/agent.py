"""The audit loop: distress check -> persona selection -> LLM + tools."""

import json
import time
from dataclasses import dataclass, field

from openai import OpenAI

from app.config import settings
from app.guardrails import detect_distress
from app.observability import log_trajectory, record_request
from app.persona import ROAST_SYSTEM_PROMPT, SUPPORT_SYSTEM_PROMPT
from app.tools import TOOL_SCHEMAS, dispatch


@dataclass
class AuditResult:
    text: str
    mode: str = "banter"  # "banter" | "support"
    steps: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0


def run_audit(message: str, history: list[dict] | None = None) -> AuditResult:
    client = OpenAI(api_key=settings.openai_api_key)
    started = time.monotonic()

    distress_hits = detect_distress(message)
    mode = "support" if distress_hits else "banter"
    system_prompt = SUPPORT_SYSTEM_PROMPT if distress_hits else ROAST_SYSTEM_PROMPT

    result = AuditResult(text="", mode=mode)
    if distress_hits:
        result.steps.append({"type": "guardrail", "distress_patterns": distress_hits})

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    messages += history or []
    messages.append({"role": "user", "content": message})

    # Support mode gets no tools: no analysis that could encourage the bet.
    tools = None if distress_hits else TOOL_SCHEMAS

    for _ in range(settings.max_agent_steps):
        kwargs = {"tools": tools} if tools else {}
        response = client.chat.completions.create(
            model=settings.model,
            messages=messages,
            temperature=settings.temperature,
            **kwargs,
        )
        if response.usage:
            result.input_tokens += response.usage.prompt_tokens
            result.output_tokens += response.usage.completion_tokens

        choice = response.choices[0].message
        if not choice.tool_calls:
            result.text = choice.content or ""
            result.steps.append({"type": "final", "content": result.text})
            break

        messages.append(
            {
                "role": "assistant",
                "content": choice.content,
                "tool_calls": [tc.model_dump() for tc in choice.tool_calls],
            }
        )
        for tool_call in choice.tool_calls:
            args = json.loads(tool_call.function.arguments or "{}")
            output = dispatch(tool_call.function.name, args)
            result.steps.append(
                {
                    "type": "tool_call",
                    "tool": tool_call.function.name,
                    "arguments": args,
                    "output": output[:2000],
                }
            )
            messages.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": output}
            )
    else:
        result.text = "Ran out of steps mid-audit. Give me the bet one leg at a time."
        result.steps.append({"type": "budget_exhausted"})

    result.latency_ms = (time.monotonic() - started) * 1000
    result.cost_usd = record_request(
        settings.model, result.input_tokens, result.output_tokens, result.latency_ms
    )
    log_trajectory(
        {
            "question": message,
            "answer": result.text,
            "mode": result.mode,
            "steps": result.steps,
            "model": settings.model,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "cost_usd": result.cost_usd,
            "latency_ms": round(result.latency_ms, 1),
        }
    )
    return result
