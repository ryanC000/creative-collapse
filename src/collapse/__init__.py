"""Poetry Collapse Benchmark.

Recreates Jacob Matthews's poetry-generation study (Cornell FREN 3526, Nov 10, 2026):
measure how homogeneous ("collapsed") a model's poems are with transparent lexical counts.

Subpackages, by owner (see the handoff doc):
    common/    shared - schemas, io, text (agreed at M0; change only with everyone's sign-off)
    prompts/   Task 1 - form x subject grid, meta-prompt, validation
    generate/  Task 2 - model adapters, generation runner, output parsing
    metrics/   Task 3 - measures 1-5 and 7-9
    rhyme/     Task 3 - measure 6 (rhyme laziness)
    baseline/  Task 4 - random (shuffled) baseline
    report/    Task 4 - bootstrap intervals and report
"""

__version__ = "0.1.0"
DEFAULT_SEED = 42
