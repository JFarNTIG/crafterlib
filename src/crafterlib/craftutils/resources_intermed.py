"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""
from typing import Iterable

from crafterlib import GameCraftingData
from crafterlib.craftutils._resources import get_sources_for

__all__ = ["get_intermed_resources", "get_intermed_resources_for"]


def get_intermed_resources(game_data: GameCraftingData) -> Iterable[str]:
    """List intermediate resources, such as Planks.

    Args:
        game_data: The game's items and recipes.

    Returns:
        Names of items both crafted and used as ingredients.
    """
    graph = game_data.item_graph.graph
    return [name for name in graph if graph.in_degree(name) and graph.out_degree(name)]


def get_intermed_resources_for(
    game_data: GameCraftingData, item: str, recursive: bool = False
) -> dict[str, float]:
    """Find the intermediate ingredients needed to craft one unit of an item.

    Args:
        game_data: The game's items and recipes.
        item: The product name.
        recursive: Include ingredients of intermediate recipes.

    Returns:
        Craftable ingredients and their amounts, including fractional quantities.

    Raises:
        ValueError: If the item is unknown or recursive expansion encounters a recipe cycle.
    """
    graph = game_data.item_graph.graph
    amounts = get_sources_for(game_data, item, recursive)
    return {name: count for name, count in amounts.items() if graph.in_degree(name)}
