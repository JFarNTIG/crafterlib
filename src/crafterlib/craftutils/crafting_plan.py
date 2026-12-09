
"""This file is part of crafterlib.

SPDX-License-Identifier: MIT
"""

import math
from typing import Dict, NamedTuple

import networkx as nx

from crafterlib import GameCraftingData, ItemGraph


class CraftingPlan(NamedTuple):
    ingredients: Dict[str, float]
    leftovers: Dict[str, float]


def make_crafting_plan(
    game_data: GameCraftingData,
    products: Dict[str, float],
) -> CraftingPlan:
    """Create a crafting plan for the requested products.

    The crafting plan consists of a dict of minimum necessary ingredients
    and a dict of leftovers. The ingredients are ordered so that
    prerequisites appear before the items that depend on them.

    Args:
        game_data: The crafting data containing items and recipes.
        products: A dict mapping desired product names to required amounts.

    Returns:
        A CraftingPlan containing the required ingredients and leftovers.

    Raises:
        ValueError: If a requested item is unknown or an amount is negative.

    Example:
        To craft 23 Iron Pickaxes:

        >>> plan = make_crafting_plan(game_data, {"Iron Pickaxe": 23})
        >>> plan.ingredients["Iron Pickaxe"]
        23
    """
    graph = game_data.item_graph.graph
    required: Dict[str, float] = {}

    # Validate the requested products and combine duplicate quantities.
    for item, amount in products.items():
        if item not in graph:
            raise ValueError(f"Unknown item: {item}")

        if amount < 0:
            raise ValueError(f"Amount cannot be negative: {amount}")

        if amount == 0:
            continue

        required[item] = required.get(item, 0) + amount

    # No crafting is necessary if no positive quantities were requested.
    if not required:
        return CraftingPlan({}, {})

    def resolve_item(item, selected_recipes, active_items):
        """Find all valid recipe selections for an item and its ingredients.

        active_items tracks the current recursion path. This allows us to
        detect circular dependencies without incorrectly rejecting other
        valid recipes for the same item.
        """

        # The item is already being explored in this branch.
        # Following this dependency would create a circular recipe.
        if item in active_items:
            return [], [item]

        # A recipe for this item has already been selected.
        if item in selected_recipes:
            return [selected_recipes], []

        recipes = game_data.get_recipes_for_item(item)

        # An item without recipes is considered a raw ingredient.
        if not recipes:
            candidate = selected_recipes.copy()
            candidate[item] = None
            return [candidate], []

        valid_selections = []
        cycle_targets = []

        # Try every available recipe for the current item.
        for recipe in recipes:
            candidate = selected_recipes.copy()
            candidate[item] = recipe

            # Each recipe can have multiple ingredients.
            # Keep track of every valid combination while resolving them.
            partial_selections = [candidate]

            for ingredient in recipe.ingredients:
                next_selections = []

                # Resolve each ingredient for every currently valid
                # combination of previously selected recipes.
                for partial in partial_selections:
                    results, targets = resolve_item(
                        ingredient,
                        partial,
                        active_items + (item,),
                    )

                    next_selections.extend(results)
                    cycle_targets.extend(targets)

                partial_selections = next_selections

                # If an ingredient makes every combination invalid,
                # there is no reason to continue exploring this recipe.
                if not partial_selections:
                    break

            valid_selections.extend(partial_selections)

        # Return every valid recipe combination found.
        if valid_selections:
            return valid_selections, []

        # If every failed recipe eventually leads back to this item,
        # treat it as a raw ingredient instead.
        if cycle_targets and all(
            target == item for target in cycle_targets
        ):
            candidate = selected_recipes.copy()
            candidate[item] = None
            return [candidate], []

        # No valid recipe combination could be found.
        return [], cycle_targets

    def calculate_plan(selected_recipes):
        """Calculate the required ingredients and leftovers for one selection."""

        selected_graph = ItemGraph()

        # Build a dependency graph where ingredients point to the products
        # that require them.
        for item, recipe in selected_recipes.items():
            selected_graph.graph.add_node(item)

            if recipe is None:
                continue

            product_amount = recipe.products[item]

            for ingredient, amount in recipe.ingredients.items():
                selected_graph.graph.add_edge(
                    ingredient,
                    item,
                    weight=amount / product_amount,
                )

        # Topological sorting ensures that every ingredient appears
        # before the item that depends on it.
        ordered_items = list(nx.topological_sort(selected_graph.graph))

        # Work on a copy so that evaluating one recipe selection
        # does not affect the calculations of another selection.
        current_required = required.copy()

        ingredients: Dict[str, float] = {}
        leftovers: Dict[str, float] = {}
        total_crafts = 0

        # Process products before their ingredients.
        # This allows us to calculate how many ingredients are needed
        # to produce the requested products.
        for item in reversed(ordered_items):
            required_amount = current_required.get(item, 0)

            if required_amount == 0:
                continue

            recipe = selected_recipes.get(item)

            if recipe is not None:
                product_amount = recipe.products[item]

                # Crafting recipes may produce multiple items at once.
                # Round up to ensure enough items are produced.
                num_crafts = math.ceil(required_amount / product_amount)
                actual_amount = num_crafts * product_amount

                total_crafts += num_crafts

                # Add the ingredients needed for all required crafts.
                for ingredient, amount_per_craft in recipe.ingredients.items():
                    current_required[ingredient] = (
                        current_required.get(ingredient, 0)
                        + num_crafts * amount_per_craft
                    )
            else:
                # Raw ingredients must be obtained as whole items.
                actual_amount = math.ceil(required_amount)

            ingredients[item] = actual_amount

            # Any amount produced or gathered beyond the requirement
            # is stored as a leftover.
            leftover = actual_amount - required_amount

            if leftover > 0:
                leftovers[item] = leftover

        # Preserve the dependency order in the returned dictionaries.
        ordered_ingredients = {
            item: ingredients[item]
            for item in ordered_items
            if item in ingredients
        }

        ordered_leftovers = {
            item: leftovers[item]
            for item in ordered_items
            if item in leftovers
        }

        return CraftingPlan(
            ordered_ingredients,
            ordered_leftovers,
        ), total_crafts

    def calculate_score(selected_recipes, plan, total_crafts):
        """Score a complete plan to compare it with other valid plans."""

        # Raw ingredients are the items for which no recipe was selected.
        raw_items = [
            item
            for item, recipe in selected_recipes.items()
            if recipe is None and item in plan.ingredients
        ]

        # Prefer plans that require smaller quantities of raw materials.
        total_raw_quantity = sum(
            plan.ingredients[item]
            for item in raw_items
        )

        # Prefer plans that require fewer different raw materials.
        distinct_raw_items = len(raw_items)

        # Prefer plans that produce less excess material.
        total_leftovers = sum(plan.leftovers.values())

        # Tuples are compared from left to right.
        return (
            total_raw_quantity,
            distinct_raw_items,
            total_crafts,
            total_leftovers,
        )

    # Start with an empty recipe selection.
    selections = [{}]

    # Resolve every requested product and generate all valid combinations.
    for item in required:
        next_selections = []

        for selection in selections:
            results, _ = resolve_item(
                item,
                selection,
                (),
            )

            next_selections.extend(results)

        selections = next_selections

        # No valid recipe combination exists for this requested item.
        if not selections:
            raise ValueError(
                f"Unable to resolve recipes for requested item: {item}"
            )

    # Calculate and compare every complete crafting plan.
    best_plan = None
    best_score = None

    for selection in selections:
        plan, total_crafts = calculate_plan(selection)

        score = calculate_score(
            selection,
            plan,
            total_crafts,
        )

        # Keep the plan with the lowest score.
        if best_score is None or score < best_score:
            best_score = score
            best_plan = plan

    return best_plan