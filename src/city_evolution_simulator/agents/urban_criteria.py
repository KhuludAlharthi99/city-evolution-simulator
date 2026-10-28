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
    use_saturation=False,
):
    economic_count = (
        shop_count
        + commercial_building_count
        + office_count
        + industrial_count
    )

    return normalize_density(
        economic_count,
        total,
        use_saturation,
    )


# =========================================================
# P — POLLUTION
# =========================================================

def calculate_pollution(
    road_count,
    industrial_count,
    park_count,
    green_area_count,
    green_corridor_count,
    total,
    use_saturation=False,
):
    """
    P = Pollution Pressure

    Pollution sources:
        roads + industrial units

    Green mitigation:
        parks + green areas + green corridors

    Lower P is better.
    """

    pollution_source_count = (
        road_count
        + industrial_count
    )

    pollution_sources = normalize_density(
        pollution_source_count,
        total,
        use_saturation,
    )

    green_count = (
        park_count
        + green_area_count
        + green_corridor_count
    )

    green_mitigation = normalize_density(
        green_count,
        total,
        use_saturation,
    )

    pollution = max(
        0.0,
        pollution_sources - green_mitigation,
    )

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
    A = Accessibility Density

    Accessibility features:
        roads + public transport hubs

    center_accessibility is kept as a parameter for compatibility,
    but should only be included after it is normalized to the
    same scale as the other criteria.
    """

    accessibility_count = (
        road_count
        + transport_hub_count
    )

    accessibility = normalize_density(
        accessibility_count,
        total,
        use_saturation,
    )

    return accessibility


# =========================================================
# L — LIVABILITY
# =========================================================

def calculate_livability(
    residential_count,
    total,
    use_saturation=False,
):
    residential_density = normalize_density(
        residential_count,
        total,
        use_saturation,
    )

    return residential_density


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
    S = Service Density

    Services include:
        - schools
        - hospitals
        - worship places
        - commercial amenities
    """

    service_count = (
        school_count
        + hospital_count
        + worship_count
        + commercial_amenities_count
    )

    services = normalize_density(
        service_count,
        total,
        use_saturation,
    )

    return services