"""Step 2: prompt variation through a meta-prompt. Owner: Task 1."""

from __future__ import annotations

import random
import re

from collapse import DEFAULT_SEED

# [added] The original wording isn't in the notes. Changed from the handoff doc's draft:
# the request names only the form and the subject - no tone, length or audience
# instructions - so prompts vary in phrasing only, not in what they ask for.
METAPROMPT = """\
Write one request that a person might type to an AI assistant asking for a poem.
The poem must be a {form} about {subject}.
Write it the way a real user would: casual or formal wording, with the form and the subject
in either order. Mention only the form and the subject: add no tone, length, audience or
other instructions.
Return only the request."""

# Sampling defaults for generator calls; generators.yaml values override them.
DEFAULT_TEMPERATURE = 1.0
DEFAULT_TOP_P = 1.0
DEFAULT_MAX_TOKENS = 200

_THINK = re.compile(r"<think>.*?(</think>|$)", re.DOTALL | re.IGNORECASE)
_QUOTES = "\"'“”‘’`"
_LABEL = re.compile(r"^\s*(request|prompt|user)\s*:\s*", re.IGNORECASE)


def render_metaprompt(form: str, subject: str) -> str:
    """Fill METAPROMPT for one (form, subject) pair."""
    return METAPROMPT.format(form=form, subject=subject)


def clean_request(text: str) -> str:
    """Reduce a generator's raw reply to the bare request.

    Drops reasoning blocks (<think>...</think>), a preamble line ending in ':'
    ("Here's a request:"), a "Request:" label, wrapping quotes or markdown, and anything
    after the first paragraph (e.g. "Let me know if you want another!").
    """
    text = _THINK.sub("", text).strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paragraphs) > 1 and paragraphs[0].endswith(":"):
        paragraphs = paragraphs[1:]
    if not paragraphs:
        return ""
    lines = [ln.strip() for ln in paragraphs[0].splitlines() if ln.strip()]
    if len(lines) > 1 and lines[0].endswith(":"):  # preamble without a blank line after it
        lines = lines[1:]
    request = " ".join(lines)
    request = _LABEL.sub("", request).strip()
    request = request.strip("*_").strip()
    if len(request) >= 2 and request[0] in _QUOTES and request[-1] in _QUOTES:
        request = request[1:-1].strip()
    return request


def generate_prompt(pair: dict, generator: dict, client) -> str:
    """One API call: send the rendered meta-prompt to `generator` and return the request text.

    `client` is a collapse.generate.adapters.ChatClient (or anything with the same
    .complete() method); use `.complete(...).text`. Strip surrounding quotes/whitespace.
    Sampling settings come from the generator dict (temperature, top_p, max_tokens), so
    merge generators.yaml's top-level defaults into each entry before calling.
    """
    completion = client.complete(
        render_metaprompt(pair["form"], pair["subject"]),
        temperature=generator.get("temperature", DEFAULT_TEMPERATURE),
        top_p=generator.get("top_p", DEFAULT_TOP_P),
        max_tokens=generator.get("max_tokens", DEFAULT_MAX_TOKENS),
        system=None,
    )
    return clean_request(completion.text)


def assign_generators(
    pairs: list[dict], generators: list[dict], seed: int = DEFAULT_SEED
) -> list[tuple[dict, dict]]:
    """Balanced rotation: each generator gets len(pairs)/len(generators) pairs (+-1),
    assigned in a seeded random order. Returns [(pair, generator), ...] in pair order."""
    if not generators:
        raise ValueError("need at least one generator")
    slots = [i % len(generators) for i in range(len(pairs))]
    random.Random(seed).shuffle(slots)
    return [(pair, generators[slot]) for pair, slot in zip(pairs, slots)]
