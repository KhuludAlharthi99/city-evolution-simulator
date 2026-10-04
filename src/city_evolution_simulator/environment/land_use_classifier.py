"""
    Land-use classification adapted from the functional-area
    method used in:

    "Identification and analysis of urban functional area
    in Hangzhou based on OSM and POI data"

    Project rules:
    - Empty cell -> no_data
    - Dominant function >= 50% -> that function
    - Otherwise -> mixed_use
    """

import math

class LandUseClassifier:

    WEIGHTS = {
        "residential": 30,
        "commercial": 25,
        "industrial": 70,
        "green": 80,
    }

    BANDWIDTH = 1000.0


    # -------------------------------------------------
    # Initial OSM classification
    # -------------------------------------------------

    def extract_pois(self, osm):

        pois = []

        for _, feature in osm.iterrows():

            function = self._get_function(feature)

            if function is None:
                continue

            point = feature.geometry.representative_point()

            pois.append(
                (
                    point.x,
                    point.y,
                    function,
                )
            )

        return pois


    def initial_scores(
        self,
        geometry,
        pois,
    ):

        center = geometry.centroid

        scores = {
            name: 0.0
            for name in self.WEIGHTS
        }

        for x, y, function in pois:

            distance = math.hypot(
                x - center.x,
                y - center.y,
            )

            if distance >= self.BANDWIDTH:
                continue

            kde = (
                1
                - (
                    distance
                    / self.BANDWIDTH
                ) ** 2
            ) ** 2

            scores[function] += (
                kde
                * self.WEIGHTS[function]
            )

        return scores


    # -------------------------------------------------
    # Initial physical counts used for later changes
    # -------------------------------------------------

    def classification_features(
        self,
        inside,
    ):

        residential = 0
        commercial = 0
        industrial = 0
        green = 0

        for _, feature in inside.iterrows():

            function = self._get_function(
                feature
            )

            if function == "residential":
                residential += 1

            elif function == "commercial":
                commercial += 1

            elif function == "industrial":
                industrial += 1

            elif function == "green":
                green += 1

        return {
            "residential_buildings":
                float(residential),

            "commercial_facilities":
                float(commercial),

            "industrial_facilities":
                float(industrial),

            "green_features":
                float(green),
        }


    # -------------------------------------------------
    # Classification
    # -------------------------------------------------

    def classify_scores(
        self,
        scores,
        has_features=True,
    ):

        if not has_features:
            return "no_data"

        total = sum(
            scores.values()
        )

        if total == 0:
            return "mixed_use"

        ratios = {
            name: score / total
            for name, score
            in scores.items()
        }

        land_use, ratio = max(
            ratios.items(),
            key=lambda item: item[1],
        )

        if ratio >= 0.50:
            return land_use

        return "mixed_use"


    # -------------------------------------------------
    # Reclassification after an Agent action
    # -------------------------------------------------

    def reclassify(self, cell):

        scores = {
            "residential":
                cell.features.get(
                    "_base_score_residential",
                    0.0,
                ),

            "commercial":
                cell.features.get(
                    "_base_score_commercial",
                    0.0,
                ),

            "industrial":
                cell.features.get(
                    "_base_score_industrial",
                    0.0,
                ),

            "green":
                cell.features.get(
                    "_base_score_green",
                    0.0,
                ),
        }

        current = {
            "residential":
                cell.features.get(
                    "residential_buildings",
                    0.0,
                ),

            "commercial":
                cell.features.get(
                    "commercial_facilities",
                    0.0,
                ),

            "industrial":
                cell.features.get(
                    "industrial_facilities",
                    0.0,
                ),

            "green":
                cell.features.get(
                    "green_features",
                    0.0,
                ),
        }

        baseline = {
            function:
                cell.features.get(
                    f"_base_{function}",
                    0.0,
                )

            for function in current
        }

        # Apply only the changes introduced
        # during the simulation.
        for function in current:

            difference = (
                current[function]
                - baseline[function]
            )

            scores[function] = max(
                0.0,
                scores[function]
                + difference
                * self.WEIGHTS[function],
            )

        has_features = any(
            value > 0
            for key, value
            in cell.features.items()
            if not key.startswith("_")
        )

        return self.classify_scores(
            scores,
            has_features,
        )


    # -------------------------------------------------
    # OSM -> functional category
    # -------------------------------------------------

    def _get_function(
        self,
        feature,
    ):

        building = self._tag(
            feature.get("building")
        )

        landuse = self._tag(
            feature.get("landuse")
        )

        leisure = self._tag(
            feature.get("leisure")
        )

        amenity = self._tag(
            feature.get("amenity")
        )

        shop = self._tag(
            feature.get("shop")
        )

        office = self._tag(
            feature.get("office")
        )


        if (
            building in {
                "industrial",
                "warehouse",
                "factory",
            }
            or landuse == "industrial"
        ):
            return "industrial"


        if (
            leisure in {
                "park",
                "garden",
                "recreation_ground",
            }
            or landuse in {
                "grass",
                "forest",
                "meadow",
            }
        ):
            return "green"


        if (
            building in {
                "commercial",
                "retail",
                "office",
                "hotel",
            }

            or landuse in {
                "commercial",
                "retail",
            }

            or shop is not None
            or office is not None

            or amenity in {
                "restaurant",
                "cafe",
                "fast_food",
                "bank",
                "pharmacy",
                "marketplace",
            }
        ):
            return "commercial"


        if (
            building in {
                "residential",
                "apartments",
                "house",
                "detached",
                "terrace",
                "dormitory",
            }

            or landuse == "residential"
        ):
            return "residential"

        return None


    def _tag(
        self,
        value,
    ):

        if value is None:
            return None

        value = str(
            value
        ).strip().lower()

        if value in {
            "",
            "nan",
            "none",
            "<na>",
        }:
            return None

        return value