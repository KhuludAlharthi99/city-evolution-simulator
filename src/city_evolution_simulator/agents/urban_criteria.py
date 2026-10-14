# urban_criteria.py


def normalize_density(count, total, use_saturation=True):
    """
    Converts a raw feature count into a district density.

    If saturation is enabled:
        density = count / total
        normalized = density / (1 + density)

    This keeps the value below 1 and gives diminishing returns.

    If saturation is disabled:
        returns count / total directly.
    """

    if total <= 0:
        return 0.0

    density = count / total

    if use_saturation:
        return density / (1.0 + density)

    return density


# =========================================================
# E — ECONOMIC VALUE
# =========================================================

def calculate_economic_value(
    shop_count,
    commercial_building_count,
    office_count,
    industrial_count,
    total,
    main_road_accessibility,
    use_saturation=False,
):
    """
    E =
        Commercial Activity
        + Industrial Activity
        + Main Road Accessibility
        --------------------------------
                     3
    """

    commercial_activity = normalize_density(
        shop_count
        + commercial_building_count
        + office_count,
        total,
        use_saturation,
    )

    industrial_activity = normalize_density(
        industrial_count,
        total,
        use_saturation,
    )

    economic_value = (
        commercial_activity
        + industrial_activity
        + main_road_accessibility
    ) / 3.0

    return economic_value


# =========================================================
# P — POLLUTION
# =========================================================

def calculate_pollution(
    road_count,
    industrial_count,
    total,
    use_saturation=False,
):
    """
    P =
        Road Exposure
        + Industrial Exposure
        ----------------------
                  2
    """

    road_exposure = normalize_density(
        road_count,
        total,
        use_saturation,
    )

    industrial_exposure = normalize_density(
        industrial_count,
        total,
        use_saturation,
    )

    pollution = (
        road_exposure
        + industrial_exposure
    ) / 2.0

    return pollution


# =========================================================
# A — ACCESSIBILITY
# =========================================================

def calculate_accessibility(
    road_count,
    transport_hub_count,
    total,
    center_accessibility,
    use_saturation=False,
):
    """
    A =
        Road Access
        + Transport Hub Access
        + City Center Accessibility
        ---------------------------
                    3
    """

    road_access = normalize_density(
        road_count,
        total,
        use_saturation,
    )

    transport_hub_access = normalize_density(
        transport_hub_count,
        total,
        use_saturation,
    )

    accessibility = (
        road_access
        + transport_hub_access
        + center_accessibility
    ) / 3.0

    return accessibility


# =========================================================
# L — LIVABILITY
# =========================================================

def calculate_livability(
    residential_count,
    park_count,
    green_area_count,
    green_corridor_count,
    total,
    use_saturation=False,
):
    """
    L =
        Residential Density
        + Green Density
        -------------------
                 2
    """

    residential_density = normalize_density(
        residential_count,
        total,
        use_saturation,
    )

    green_count = (
        park_count
        + green_area_count
        + green_corridor_count
    )

    green_density = normalize_density(
        green_count,
        total,
        use_saturation,
    )

    livability = (
        residential_density
        + green_density
    ) / 2.0

    return livability


# =========================================================
# S — SERVICES
# =========================================================

def calculate_services(
    school_count,
    hospital_count,
    worship_count,
    commercial_amenities_count,
    total,
    use_saturation=False,
):
    """
    S =
        School Access
        + Healthcare Access
        + Worship Access
        + Commercial Service Access
        ----------------------------
                     4
    """

    school_access = normalize_density(
        school_count,
        total,
        use_saturation,
    )

    healthcare_access = normalize_density(
        hospital_count,
        total,
        use_saturation,
    )

    worship_access = normalize_density(
        worship_count,
        total,
        use_saturation,
    )

    commercial_service_access = normalize_density(
        commercial_amenities_count,
        total,
        use_saturation,
    )

    services = (
        school_access
        + healthcare_access
        + worship_access
        + commercial_service_access
    ) / 4.0

    return services