"""Seeded randomized differential coverage with reproducible seeds."""

from __future__ import annotations

from pathlib import Path

import pytest
from support.checks import run_and_compare
from support.generators import RANDOM_CATEGORIES

CATEGORIES = list(RANDOM_CATEGORIES)


@pytest.mark.parametrize("category", CATEGORIES)
def test_seeded_randomized_category(struct_cli: Path, category: str) -> None:
    seed, generator, expected_count = RANDOM_CATEGORIES[category]
    cases = generator()
    assert len(cases) == expected_count, (
        f"{category} generated {len(cases)} cases, expected {expected_count}"
    )
    for index, case in enumerate(cases):
        assert case.category == category
        assert case.seed == seed
        assert case.index == index
    run_and_compare(struct_cli, cases)


def test_random_category_seeds_are_distinct() -> None:
    seeds = [seed for seed, _, _ in RANDOM_CATEGORIES.values()]
    assert len(seeds) == len(set(seeds))


def test_random_category_reproducibility() -> None:
    for category, (_, generator, _) in RANDOM_CATEGORIES.items():
        first = generator()
        second = generator()
        assert first == second, f"{category} is not deterministic"
