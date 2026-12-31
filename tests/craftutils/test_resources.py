"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""
from unittest import TestCase

from crafterlib import GameCraftingData, Item, Recipe
from crafterlib.craftutils import (
    get_adv_resources,
    get_basic_resources,
    get_basic_resources_for,
    get_intermed_resources,
    get_intermed_resources_for,
)


class TestResources(TestCase):
    def setUp(self) -> None:
        self.data = GameCraftingData(
            "workshop",
            items=[Item(1, "unused", set())],
            recipes=[
                Recipe(1, "craft", ingredients={"log": 1}, products={"plank": 4}),
                Recipe(2, "craft", ingredients={"plank": 2}, products={"stick": 4}),
                Recipe(
                    3,
                    "craft",
                    ingredients={"stick": 2, "plank": 3, "stone": 1},
                    products={"tool": 1},
                ),
            ],
        )

    def test_classification_omits_unused_items(self) -> None:
        self.assertCountEqual(get_basic_resources(self.data), ["log", "stone"])
        self.assertCountEqual(get_intermed_resources(self.data), ["plank", "stick"])
        self.assertCountEqual(get_adv_resources(self.data), ["tool"])

    def test_direct_resources_are_per_unit(self) -> None:
        assert get_basic_resources_for(self.data, "plank") == {"log": 0.25}
        assert get_basic_resources_for(self.data, "tool") == {"stone": 1}
        assert get_intermed_resources_for(self.data, "tool") == {"stick": 2, "plank": 3}

    def test_recursive_resources_include_every_path(self) -> None:
        # Three planks for the tool and another plank for its two sticks.
        assert get_basic_resources_for(self.data, "tool", recursive=True) == {"log": 1, "stone": 1}
        assert get_intermed_resources_for(self.data, "tool", recursive=True) == {
            "stick": 2,
            "plank": 4,
        }

    def test_raw_material_needs_no_resources(self) -> None:
        assert get_basic_resources_for(self.data, "log", recursive=True) == {}
        assert get_intermed_resources_for(self.data, "log") == {}

    def test_unknown_item(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown item"):
            get_basic_resources_for(self.data, "unknown")

    def test_cycles_only_affect_recursive_queries_that_reach_them(self) -> None:
        self.data.item_graph.add_recipes(
            [
                Recipe(4, "pack", ingredients={"ingot": 9}, products={"block": 1}),
                Recipe(5, "unpack", ingredients={"block": 1}, products={"ingot": 9}),
            ]
        )
        assert get_intermed_resources_for(self.data, "block") == {"ingot": 9}
        assert get_basic_resources_for(self.data, "stick", recursive=True) == {"log": 0.125}
        with self.assertRaisesRegex(ValueError, "cycle"):
            get_intermed_resources_for(self.data, "block", recursive=True)
