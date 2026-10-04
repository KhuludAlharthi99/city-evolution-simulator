"""
Cultural Evolution module.
 

Implements the belief-space influence/resistance mechanism from
Section 4.2.5 (Algorithm 1), adapted from Alharthi et al., "Resist/Influence!
Evolving for Co-existing Subcultures in Robot Swarms" [18].

Key idea (Figure 4.3):
  - An agent may be INFLUENCED by a neighboring agent with a higher
    influence_rate: its belief_weights shift toward the neighbor's
    prioritized criterion.
  - Whether that shift actually changes the agent's ACTION depends on its
    resistance_rate: high resistance -> keeps acting on old beliefs even if
    influenced.

See CulturalEvolutionBase in interfaces.py for the exact contract.
"""

import random

from city_evolution_simulator.interfaces import (
    CulturalEvolutionBase,
    DistrictAgent,
    URBAN_CRITERIA,
)


class BeliefSpaceCulturalEvolution(CulturalEvolutionBase):

    def __init__(self, noise_strength: float = 0.01, verbose: bool = False):
        self.noise_strength = noise_strength
        self.verbose = verbose

        self.social_transmission = []
        self.self_updates = []

#####################
    def get_neighbors(
        self,
        agent: DistrictAgent,
        agents: list[DistrictAgent],
    ) -> list[DistrictAgent]:
        """Return agents controlling neighboring districts."""

        return [
            other
            for other in agents
            if other.agent_id in agent.neighbor_ids
        ]

########################

    def apply_influence(
        self,
        agent: DistrictAgent,
        neighbors: list[DistrictAgent],
    ) -> dict[str, float]:
        """
        Update the agent's belief space through cultural influence.
        """

        new_beliefs = agent.belief_weights.copy()

        for neighbor in neighbors:

            #Original influence calculation
            influence_prob = (
                neighbor.influence_rate
                * (1 - agent.influence_rate)
            )

            for criterion in URBAN_CRITERIA:

                #Decide whether influence happens for this criterion
                if random.random() < influence_prob:

                    current_belief = new_beliefs[criterion]

                    #The neighbor's actual personality is the source of cultural influence
                    influencer_value = (
                        neighbor.personality_weights[criterion]
                    )

                    new_value = (
                        current_belief
                        + influence_prob
                        * (influencer_value - current_belief)
                        + random.gauss(0, self.noise_strength)
                    )

                    # Keep value between 0 and 1.
                    new_beliefs[criterion] = min(
                        max(new_value, 0.0),
                        1.0,
                    )

        return self._normalize_weights(new_beliefs)

#####################
    def apply_resistance(
        self,
        agent: DistrictAgent,
        new_belief_weights: dict[str, float],
    ) -> bool:
        """
        Move the agent's personality toward its final belief space
        according to its resistance rate.

        Returns True if the personality changed.
        """

        agent.belief_weights = self._normalize_weights(
            new_belief_weights
        )

        old_personality = agent.personality_weights.copy()

        #Original resistance calculation
        update_weight = 1 - agent.resistance_rate

        new_personality = {}

        for criterion in URBAN_CRITERIA:

            personality_value = old_personality[criterion]
            belief_value = agent.belief_weights[criterion]

            new_value = (
                personality_value
                + update_weight
                * (belief_value - personality_value)
                + random.gauss(0, self.noise_strength)
            )

            new_personality[criterion] = min(
                max(new_value, 0.0),
                1.0,
            )

        new_personality = self._normalize_weights(
            new_personality
        )

        changed = self._weights_changed(
            old_personality,
            new_personality,
        )

        agent.personality_weights = new_personality

        return changed

#######################
    def step(
        self,
        agents: list[DistrictAgent],
    ) -> list[int]:
        """
        Perform one cultural-evolution round.

        Each agent randomly selects one available neighbor.
        The same pair cannot interact twice in the same round.
        An agent may participate in multiple different interactions.

        Beliefs update sequentially during interaction.
        Resistance is applied once after all interactions.
        """

        interacted_pairs = set()
        influenced_agent_ids = set()

        self.social_transmission = []
        self.self_updates = []

        #Randomize who gets the first opportunity to interact
        interaction_order = agents.copy()
        random.shuffle(interaction_order)

        for agent in interaction_order:

            neighbors = self.get_neighbors(
                agent,
                agents,
            )

            #Remove neighbors already paired with this agent
            available_neighbors = [
                neighbor
                for neighbor in neighbors
                if frozenset({
                    agent.agent_id,
                    neighbor.agent_id,
                }) not in interacted_pairs
            ]

            if not available_neighbors:
                continue

            #Randomly choose one neighboring agent
            selected_neighbor = random.choice(
                available_neighbors
            )

            pair = frozenset({
                agent.agent_id,
                selected_neighbor.agent_id,
            })

            #Prevent this exact pair from interacting again
            interacted_pairs.add(pair)

            #Determine the main influencer
            if agent.influence_rate >= selected_neighbor.influence_rate:
                influencer = agent
                influencee = selected_neighbor
            else:
                influencer = selected_neighbor
                influencee = agent

            if self.verbose:
                print(
                    f"Agent {influencer.agent_id} interacting with "
                    f"Agent {influencee.agent_id}"
                )

            #Main influence:
            # influencer -> influencee
            old_beliefs = influencee.belief_weights.copy()

            new_beliefs = self.apply_influence(
                influencee,
                [influencer],
            )

            if self._weights_changed(
                old_beliefs,
                new_beliefs,
            ):
                #Update immediately so later interactions use the newest belief space
                influencee.belief_weights = new_beliefs
                influenced_agent_ids.add(
                    influencee.agent_id
                )

            #Reverse influence
            # influencee -> influencer
            old_beliefs = influencer.belief_weights.copy()

            new_beliefs = self.apply_influence(
                influencer,
                [influencee],
            )

            if self._weights_changed(
                old_beliefs,
                new_beliefs,
            ):
                influencer.belief_weights = new_beliefs
                influenced_agent_ids.add(
                    influencer.agent_id
                )

            self.social_transmission.append(
                (
                    influencer.agent_id,
                    influencee.agent_id,
                )
            )

        #Apply resistance only after ALL interactions finish
        for agent in agents:

            if agent.agent_id not in influenced_agent_ids:
                continue

            changed = self.apply_resistance(
                agent,
                agent.belief_weights,
            )

            if changed:
                self.self_updates.append(
                    agent.agent_id
                )


       
        return self.self_updates

######################
    def _normalize_weights(
        self,
        weights: dict[str, float],
    ) -> dict[str, float]:
        """Keep E/P/A/L/S weights between 0 and 1 and summing to 1."""

        weights = {
            criterion: min(
                max(weights[criterion], 0.0),
                1.0,
            )
            for criterion in URBAN_CRITERIA
        }

        total = sum(weights.values())

        if total == 0:
            equal_weight = 1.0 / len(URBAN_CRITERIA)

            return {
                criterion: equal_weight
                for criterion in URBAN_CRITERIA
            }

        return {
            criterion: weights[criterion] / total
            for criterion in URBAN_CRITERIA
        }

#########################
    def _weights_changed(
        self,
        old_weights: dict[str, float],
        new_weights: dict[str, float],
        tolerance: float = 1e-12,
    ) -> bool:
        """Check whether at least one weight changed."""

        return any(
            abs(
                old_weights[criterion]
                - new_weights[criterion]
            ) > tolerance
            for criterion in URBAN_CRITERIA
        )
