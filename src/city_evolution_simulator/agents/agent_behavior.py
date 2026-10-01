‏‏def get_feasible_actions(
‏    self,
‏    agent: DistrictAgent,
‏    district: District,
‏    city: CityState,
‏    config: ScenarioConfig,
‏) -> list[ActionChoice]:
    """
‏    Return actions that can actually be applied to the district.

‏    An action is feasible when:
‏    1. The district has enough cells for the action.
‏    2. The required cell range is satisfied.
‏    3. Removal actions only appear when the corresponding feature exists.
    """

‏    actions = []

‏    district_cells = getattr(district, "cells", [])
‏    number_of_cells = len(district_cells)

‏    for action_name, (min_cells, max_cells) in ACTION_CELL_REQUIREMENTS.items():

‏        # Check whether the district has enough cells
‏        if number_of_cells < min_cells:
‏            continue

‏        target_size = min(max_cells, number_of_cells)

‏        # Remove actions only if the feature currently exists
‏        feature_changes = ACTION_FEATURE_CHANGES.get(action_name, {})

‏        valid = True

‏        for feature, change in feature_changes.items():
‏            if change < 0:
‏                current_value = getattr(district, feature, 0)

‏                if current_value <= 0:
‏                    valid = False
‏                    break

‏        if not valid:
‏            continue

‏        # Use a simple deterministic target selection
‏        target_cells = list(district_cells[:target_size])

‏        if not target_cells:
‏            continue

‏        actions.append(
‏            ActionChoice(
‏                action_name=action_name,
‏                target_cells=target_cells,
            )
        )

‏    return actions


‏def select_action(
‏    self,
‏    agent: DistrictAgent,
‏    district: District,
‏    city: CityState,
‏    config: ScenarioConfig,
‏    environment: CityEnvironmentBase,
‏) -> ActionChoice | None:
    """
‏    Select the action that provides the highest improvement
‏    according to the agent's beliefs and the user's scenario weights.

‏    Each feasible action is simulated on a copy of the city first.
‏    The real city is changed only after the action is selected.
    """

‏    feasible_actions = self.get_feasible_actions(
‏        agent=agent,
‏        district=district,
‏        city=city,
‏        config=config,
    )

‏    if not feasible_actions:
‏        return None

‏    current_criteria = self.compute_urban_criteria(district)

‏    current_performance = self.compute_local_performance(
‏        agent=agent,
‏        criteria=current_criteria,
‏        config=config,
    )

‏    best_action = None
‏    best_score = float("-inf")

‏    # Agent's current belief weights
‏    weights = {
‏        "E": agent.belief_weights.get("E", 0.0),
‏        "P": agent.belief_weights.get("P", 0.0),
‏        "A": agent.belief_weights.get("A", 0.0),
‏        "L": agent.belief_weights.get("L", 0.0),
‏        "S": agent.belief_weights.get("S", 0.0),
    }

‏    for action in feasible_actions:

‏        # Work on a copy so the real city is not modified
‏        simulated_city = copy.deepcopy(city)

‏        try:
‏            environment.apply_cell_changes(
‏                simulated_city,
‏                district.id,
‏                action.target_cells,
‏                ACTION_FEATURE_CHANGES.get(action.action_name, {}),
            )
‏        except Exception:
‏            continue

‏        # Find the updated district
‏        simulated_district = next(
            (
‏                d
‏                for d in simulated_city.districts
‏                if d.id == district.id
            ),
‏            None,
        )

‏        if simulated_district is None:
‏            continue

‏        new_criteria = self.compute_urban_criteria(
‏            simulated_district
        )

‏        # Calculate criterion changes
‏        criterion_changes = {
‏            key: new_criteria[key] - current_criteria[key]
‏            for key in ["E", "P", "A", "L", "S"]
        }

‏        # Weighted improvement
‏        weighted_change = (
‏            weights["E"] * criterion_changes["E"]
‏            - weights["P"] * criterion_changes["P"]
‏            + weights["A"] * criterion_changes["A"]
‏            + weights["L"] * criterion_changes["L"]
‏            + weights["S"] * criterion_changes["S"]
        )

‏        # New overall performance
‏        new_performance = self.compute_local_performance(
‏            agent=agent,
‏            criteria=new_criteria,
‏            config=config,
        )

‏        performance_improvement = (
‏            new_performance - current_performance
        )

‏        # Small cost for larger actions
‏        action_size = len(action.target_cells)

‏        _, max_cells = ACTION_CELL_REQUIREMENTS.get(
‏            action.action_name,
            (1, 1),
        )

‏        normalized_size = action_size / max(max_cells, 1)

‏        action_cost = 0.05 * normalized_size

‏        # Final evaluation score
‏        final_score = (
‏            weighted_change
‏            + (0.50 * performance_improvement)
‏            - action_cost
        )

‏        if final_score > best_score:
‏            best_score = final_score
‏            best_action = action

‏    # Do not select an action that has no positive benefit
‏    if best_action is None or best_score <= 0:
‏        return None

‏    return best_action
