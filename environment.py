from dataclasses import dataclass


@dataclass
class District:
    district_id: int
    land_use: str
    accessibility: float
    livability: float
    economic_value: float
    pollution_level: float

    def update(
        self,
        accessibility=None,
        livability=None,
        economic_value=None,
        pollution_level=None
    ):
        if accessibility is not None:
            self.accessibility = max(0, min(1, accessibility))

        if livability is not None:
            self.livability = max(0, min(1, livability))

        if economic_value is not None:
            self.economic_value = max(0, min(1, economic_value))

        if pollution_level is not None:
            self.pollution_level = max(0, min(1, pollution_level))
          import geopandas as gpd


class MapLoader:

    def load(self, file_path):
        city_map = gpd.read_file(file_path)

        if city_map.empty:
            raise ValueError("The city map is empty.")

        if city_map.crs is None:
            city_map = city_map.set_crs("EPSG:4326")

        return city_map
      import random
from .district import District


class CityEnvironment:

    LAND_USE_TYPES = [
        "residential",
        "commercial",
        "industrial",
        "green",
        "mixed_use"
    ]

    def __init__(self):
        self.districts = []

    def generate_districts(self, number_of_districts=10):

        self.districts = []

        for district_id in range(1, number_of_districts + 1):

            district = District(
                district_id=district_id,

                land_use=random.choice(
                    self.LAND_USE_TYPES
                ),

                accessibility=round(
                    random.uniform(0, 1), 2
                ),

                livability=round(
                    random.uniform(0, 1), 2
                ),

                economic_value=round(
                    random.uniform(0, 1), 2
                ),

                pollution_level=round(
                    random.uniform(0, 1), 2
                )
            )

            self.districts.append(district)

        return self.districts

    def get_district(self, district_id):

        for district in self.districts:

            if district.district_id == district_id:
                return district

        return None

    def change_land_use(self, district_id, land_use):

        if land_use not in self.LAND_USE_TYPES:
            raise ValueError(
                "Invalid land-use type."
            )

        district = self.get_district(district_id)

        if district is None:
            raise ValueError(
                "District not found."
            )

        district.land_use = land_use

    def update_district(
        self,
        district_id,
        accessibility=None,
        livability=None,
        economic_value=None,
        pollution_level=None
    ):

        district = self.get_district(district_id)

        if district is None:
            raise ValueError(
                "District not found."
            )

        district.update(
            accessibility,
            livability,
            economic_value,
            pollution_level
        )

    def display(self):

        for district in self.districts:

            print(
                f"District {district.district_id}: "
                f"{district.land_use} | "
                f"Accessibility={district.accessibility} | "
                f"Livability={district.livability} | "
                f"Economic={district.economic_value} | "
                f"Pollution={district.pollution_level}"
            )
          from .environment import CityEnvironment
from .district import District
from .map_loader import MapLoader
from city_environment import (
    CityEnvironment,
    MapLoader
)


def main():

    # Load city map
    loader = MapLoader()

    city_map = loader.load(
        "data/city_map.geojson"
    )

    print(
        f"City map loaded successfully: "
        f"{len(city_map)} features"
    )

    # Create city environment
    environment = CityEnvironment()

    environment.generate_districts(
        number_of_districts=10
    )

    # Change district land use
    environment.change_land_use(
        district_id=1,
        land_use="commercial"
    )

    # Update district properties
    environment.update_district(
        district_id=1,
        accessibility=0.9,
        livability=0.8,
        economic_value=0.7,
        pollution_level=0.2
    )

    # Display environment
    environment.display()


if __name__ == "__main__":
    main()
