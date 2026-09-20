"""
Tests for the User Interaction module.

Fill in assertions once CityUserInteraction's methods are implemented.
Since this module is UI-heavy, focus tests on the data it hands off
(map source string, list[AgentSetup]) rather than rendering.
"""

import pytest
from city_evolution_simulator.ui import CityUserInteraction
from city_evolution_simulator.interfaces import  CityState, 


def test_collect_map_input_returns_a_path_or_handle():
    ui = CityUserInteraction()
    with pytest.raises(NotImplementedError):
        ui.collect_map_input()



def test_collect_agent_setup_returns_five_agents():
    ui = CityUserInteraction()
    city = CityState(
        rows=15,
        cols=15,
        cells=[],
        districts=[]
    with pytest.raises(NotImplementedError):
        ui.collect_agent_setup()

    # TODO once implemented: assert exactly 5 AgentSetup entries are
    # returned, one per district, with valid influence/resistance rates.
