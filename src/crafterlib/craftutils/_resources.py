"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""
from graphlib import CycleError, TopologicalSorter

from crafterlib import GameCraftingData


def get_sources_for(game_data: GameCraftingData, item: str, recursive: bool) -> dict[str, float]:
    """Calculate ingredient amounts for one unit, using the item graph's recipe weights."""
    items = game_data.item_graph
    if item not in items.graph:
        raise ValueError(f"Unknown item: {item}")
    if not recursive:
        return items.get_recipe_for(item)

    # Only order the recipes reachable from this product. Unrelated cycles are harmless.
    recipes: dict[str, dict[str, float]] = {}
    pending = [item]
    while pending:
        product = pending.pop()
        if product not in recipes:
            recipes[product] = items.get_recipe_for(product)
            pending.extend(recipes[product])

    try:
        order = list(TopologicalSorter(recipes).static_order())
    except CycleError as exc:
        raise ValueError(f"Recipe cycle while calculating resources for {item}") from exc

    # Visit consumers first so all paths to a shared ingredient contribute before it expands.
    amounts = {item: 1.0}
    for product in reversed(order):
        for ingredient, weight in recipes[product].items():
            amounts[ingredient] = amounts.get(ingredient, 0.0) + amounts[product] * weight
    del amounts[item]
    return amounts
