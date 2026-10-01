def select_action( self, agent: DistrictAgent, district: District, city: CityState, feasible_actions: list[ActionChoice], current_performance: float, config: ScenarioConfig, environment: CityEnvironmentBase, ) -> Optional[ActionChoice]: """ Select the feasible action that provides the highest local performance improvement.
    Each action is simulated on a temporary copy of the city.
    The resulting local performance is compared with the
    current performance.

    The action with the highest positive performance improvement
    is selected.
    """

    if not feasible_actions:
        return None

    best_action = None
    best_improvement = 0.0

    for action in feasible_actions:

        # Simulate the action on a copy of the city.
        temporary_city = deepcopy(city)

        try:
            temporary_city = environment.apply_cell_changes(
                temporary_city,
                action.target_cells,
                action.feature_changes,
            )
        except Exception:
            continue

        # Find the affected district after applying the action.
        temporary_district = next(
            (
                d
                for d in temporary_city.districts
                if d.district_id == district.district_id
            ),
            None,
        )

        if temporary_district is None:
            continue

        # Recalculate the district criteria after the action.
        new_criteria = self.compute_urban_criteria(
            temporary_district,
            temporary_city,
        )

        # Calculate the new local performance.
        new_performance = self.compute_local_performance(
            agent,
            new_criteria,
            config,
        )

        # Measure the improvement caused by the action.
        performance_improvement = (
            new_performance - current_performance
        )

        # Keep the action with the highest improvement.
        if performance_improvement > best_improvement:
            best_improvement = performance_improvement
            best_action = action

    # If no action improves local performance,
    # the agent does not perform an action.
    return best_action
