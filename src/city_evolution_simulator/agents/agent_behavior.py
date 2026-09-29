if len(available_cells) < min_cells:
            continue

        changes = ACTION_FEATURE_CHANGES.get(
            action_name,
            {},
        )

        target_count = min(
            max_cells,
            len(available_cells),
        )

        candidate_starts = [
            0,
            len(available_cells) // 3,
            len(available_cells) // 2,
            max(
                0,
                len(available_cells) - target_count,
            ),
        ]

        seen_locations = set()

        for start in candidate_starts:
            end = start + target_count

            if end > len(available_cells):
                continue

            target_cells = available_cells[start:end]

            if len(target_cells) < min_cells:
                continue

            target_key = tuple(target_cells)

            if target_key in seen_locations:
                continue

            seen_locations.add(target_key)

            if action_name.startswith("Remove"):
                valid = True

                for coord in target_cells:
                    cell = city.cells[
                        coord[0]
                    ][coord[1]]

                    for feature_name, amount in changes.items():
                        if amount < 0:
                            current_value = float(
                                cell.features.get(
                                    feature_name,
                                    0.0,
                                )
                            )

                            if current_value <= 0:
                                valid = False
                                break

                    if not valid:
                        break

                if not valid:
                    continue

            feasible_actions.append(
                ActionChoice(
                    action_name=action_name,
                    target_cells=list(target_cells),
                    feature_changes=deepcopy(changes),
                )
            )

    return feasible_actions

def select_action(
    self,
    agent: DistrictAgent,
    district: District,
    city: CityState,
    feasible_actions: list[ActionChoice],
    current_performance: float,
    config: ScenarioConfig,
    environment: CityEnvironmentBase,
) -> Optional[ActionChoice]:
    """
    Select the best feasible action based on expected
    local performance improvement.
    """

    if not feasible_actions:
        return None

    best_action = None
    best_improvement = 0.0

    for action in feasible_actions:
        temporary_city = deepcopy(city)

        try:
            temporary_city = environment.apply_cell_changes(
                temporary_city,
                action.target_cells,
                action.feature_changes,
            )
        except NotImplementedError:
            continue
        except Exception:
            continue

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

        new_criteria = self.compute_urban_criteria(
            temporary_district,
            temporary_city,
        )

        new_performance = self.compute_local_performance(
            agent,
            new_criteria,
            config,
        )

        performance_improvement = (
            new_performance - current_performance
        )

        if performance_improvement > best_improvement:
            best_improvement = performance_improvement
            best_action = action

    return best_action
