"""Step 2: prompt variation through a meta-prompt. Owner: Task 1."""

from __future__ import annotations

from collapse import DEFAULT_SEED

# Template from Step 2 of the handoff doc ([added]: the original wording isn't in the notes).
METAPROMPT = """\
Write one request that a person might type to an AI assistant asking for a poem.
The poem must be a {form} about {subject}.
Write it the way a real user would: you may mention the subject before or after the form,
use casual or formal wording, and add at most one special instruction (tone, length, audience).
Return only the request."""


def render_metaprompt(form: str, subject: str) -> str:
    """Fill METAPROMPT for one (form, subject) pair."""
    raise NotImplementedError("Task 1: render_metaprompt")


def generate_prompt(pair: dict, generator: dict, client) -> str:
    """One API call: send the rendered meta-prompt to `generator` and return the request text.

    `client` is a collapse.generate.adapters.ChatClient (or anything with the same
    .complete() method); use `.complete(...).text`. Strip surrounding quotes/whitespace.
    """
    raise NotImplementedError("Task 1: generate_prompt")


def assign_generators(
    pairs: list[dict], generators: list[dict], seed: int = DEFAULT_SEED
) -> list[tuple[dict, dict]]:
    """Balanced rotation: each generator gets len(pairs)/len(generators) pairs (+-1),
    assigned in a seeded random order. Returns [(pair, generator), ...] in pair order."""
    raise NotImplementedError("Task 1: assign_generators")
