"""
Land-use classification using a simplified Frequency Density (FD) method.

For each land-use function i:

    Fi = ni / Ni
    Ci = Fi / sum(Fi)

where:
    ni = the amount of function-i evidence in the current cell
    Ni = the total amount of function-i evidence in the simulated city
    Ci = the normalized functional proportion of function i in the cell

Decision rule:
    no land-use evidence       -> no_data
    max(Ci) >= 0.50            -> dominant function
    otherwise                  -> mixed_use

Only these four functions compete for land use:
    residential, commercial, industrial, green

Schools, hospitals, worship places, roads, transport hubs, etc. remain
ordinary Cell.features for Agent Behavior and E/P/A/L/S calculations.
"""


class LandUseClassifier:

    FUNCTIONS = (
        "residential",
        "commercial",
        "industrial",
        "green",
    )

    DOMINANCE_THRESHOLD = 0.50


    def function_counts(self, features):
        """
        Derive four classifier evidence values from REAL urban features.

        No separate mutable 'commercial_facilities' state is kept.
        Agent actions change the raw feature itself (shops, parks, etc.),
        and these counts are derived again whenever classification runs.
        """

        residential = sum(
            max(
               0.0,
               float(features.get(name, 0.0)),
           )
           for name in (
               "residential_buildings",
               "schools",
               "hospitals",
              "worship_places",
            )
        )

        commercial = sum(
            max(
                0.0,
                float(features.get(name, 0.0)),
            )
            for name in (
                "shops",
                "offices",
                "commercial_amenities",
                "commercial_buildings",
            )
        )

        industrial = max(
            0.0,
            float(
                features.get(
                    "industrial_units",
                    0.0,
                )
            ),
        )

        green = sum(
            max(
                0.0,
                float(features.get(name, 0.0)),
            )
            for name in (
                "parks",
                "green_areas",
                "green_corridors",
            )
        )

        return {
            "residential": residential,
            "commercial": commercial,
            "industrial": industrial,
            "green": green,
        }


    def city_totals(self, cells):
        """Calculate Ni for each function across the whole city."""

        totals = {
            function: 0.0
            for function in self.FUNCTIONS
        }

        for row in cells:
            for cell in row:

                counts = self.function_counts(
                    cell.features
                )

                for function in self.FUNCTIONS:
                    totals[function] += counts[function]

        return totals


    def functional_proportions(self, cell, totals):
        """
        Return:
            counts      = ni
            fd          = Fi = ni/Ni
            proportions = Ci = Fi/sum(Fi)
        """

        counts = self.function_counts(
            cell.features
        )

        fd = {}

        for function in self.FUNCTIONS:

            ni = counts[function]
            Ni = float(
                totals.get(
                    function,
                    0.0,
                )
            )

            fd[function] = (
                ni / Ni
                if Ni > 0.0
                else 0.0
            )

        fd_sum = sum(fd.values())

        if fd_sum == 0.0:

            proportions = {
                function: 0.0
                for function in self.FUNCTIONS
            }

        else:

            proportions = {
                function:
                    fd[function] / fd_sum
                for function in self.FUNCTIONS
            }

        return counts, fd, proportions


    def classify_cell(self, cell, totals):
        """
        Classify one cell and store transparent diagnostic values.
        """

        counts, fd, proportions = (
            self.functional_proportions(
                cell,
                totals,
            )
        )

        for function in self.FUNCTIONS:

            cell.features[
                f"classifier_count_{function}"
            ] = counts[function]

            cell.features[
                f"fd_{function}"
            ] = fd[function]

            cell.features[
                f"proportion_{function}"
            ] = proportions[function]

        if sum(counts.values()) == 0.0:
            return "no_data"

        dominant_function, dominant_share = max(
            proportions.items(),
            key=lambda item: item[1],
        )

        if (
            dominant_share
            >= self.DOMINANCE_THRESHOLD
        ):
            return dominant_function

        # The source literature can distinguish mixed/comprehensive
        # cases. This simulator uses one non-dominant class.
        return "mixed_use"


    def classify_city(self, cells):
        """
        Reclassify every cell.

        This is city-wide because an action can change Ni, the denominator
        used by every cell's FD value.
        """

        totals = self.city_totals(
            cells
        )

        for row in cells:
            for cell in row:

                cell.land_use = (
                    self.classify_cell(
                        cell,
                        totals,
                    )
                )

        return totals
