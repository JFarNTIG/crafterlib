"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""
from typing import Iterable

from crafterlib import GameCraftingData

__all__ = ["get_adv_resources"]


def get_adv_resources(game_data: GameCraftingData) -> Iterable[str]:
    """List advanced resources, such as Beacons.

    Args:
        game_data: The game's items and recipes.

    Returns:
        Names of items crafted but never used as ingredients.
    """
    graph = game_data.item_graph.graph
    return [name for name in graph if graph.in_degree(name) and not graph.out_degree(name)]
