"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""
from typing import Iterable

from crafterlib import GameCraftingData
from crafterlib.craftutils._resources import get_sources_for

__all__ = ["get_basic_resources", "get_basic_resources_for"]


def get_basic_resources(game_data: GameCraftingData) -> Iterable[str]:
    """List basic resources, such as Logs.

    Args:
        game_data: The game's items and recipes.

    Returns:
        Names of items used as ingredients but never crafted.
    """
    graph = game_data.item_graph.graph
    return [name for name in graph if not graph.in_degree(name) and graph.out_degree(name)]


def get_basic_resources_for(
    game_data: GameCraftingData, item: str, recursive: bool = False
) -> dict[str, float]:
    """Find the basic ingredients needed to craft one unit of an item.

    Args:
        game_data: The game's items and recipes.
        item: The product name.
        recursive: Include ingredients of intermediate recipes.

    Returns:
        Uncraftable ingredients and their amounts, including fractional quantities.

    Raises:
        ValueError: If the item is unknown or recursive expansion encounters a recipe cycle.
    """
    graph = game_data.item_graph.graph
    amounts = get_sources_for(game_data, item, recursive)
    return {name: count for name, count in amounts.items() if not graph.in_degree(name)}
