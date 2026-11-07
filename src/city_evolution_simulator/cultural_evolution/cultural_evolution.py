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

    def __init__(
        self,
        noise_strength: float = 0.01,
        verbose: bool = True,
        differentiation_threshold: float = 0.90,
        convergence_threshold: float = 0.75,
        max_differentiation_rate: float = 0.30,
    ):
        self.noise_strength = noise_strength
        self.verbose = verbose

        self.social_transmission = []
        self.self_updates = []

        # Differentiation mechanism:
        # agents first converge normally, then gradually reassert their
        # original personalities after population convergence becomes high.
        self.differentiation_threshold = differentiation_threshold
        self.convergence_threshold = convergence_threshold
        self.max_differentiation_rate = max_differentiation_rate
        self.initial_personalities = {}

        # Differentiation switches on when convergence reaches the upper
        # threshold and switches off when convergence reaches the lower
        # threshold.
        self.differentiation_phase = False
        self.differentiation_rounds = 0

        # Only used for verbose output.
        self.cultural_round = 0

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

            # Original influence calculation
            influence_prob = (
                neighbor.influence_rate
                * (1 - agent.influence_rate)
            )

            for criterion in URBAN_CRITERIA:

                # Decide whether influence happens for this criterion
                if random.random() < influence_prob:

                    current_belief = new_beliefs[criterion]

                    # The neighbor's actual personality is the source
                    # of cultural influence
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

        # Original resistance calculation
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

    def compute_convergence(
        self,
        agents: list[DistrictAgent],
    ) -> float:
        """
        Measure similarity between the current agent personalities.

        This matches the project's existing metric:
            diversity = mean pairwise Euclidean distance
            convergence = 1 / (1 + diversity)
        """

        if len(agents) < 2:
            return 1.0

        distances = []

        for i in range(len(agents)):
            for j in range(i + 1, len(agents)):

                distance = sum(
                    (
                        agents[i].personality_weights[criterion]
                        - agents[j].personality_weights[criterion]
                    ) ** 2
                    for criterion in URBAN_CRITERIA
                ) ** 0.5

                distances.append(distance)

        diversity = sum(distances) / len(distances)

        return 1.0 / (1.0 + diversity)

    #####################

    def apply_differentiation(
        self,
        agents: list[DistrictAgent],
        differentiation_rate: float,
    ) -> list[int]:
        """
        Move each agent slightly back toward its own original personality.
        """

        changed_agent_ids = []

        for agent in agents:

            original_personality = self.initial_personalities.get(
                agent.agent_id
            )

            if original_personality is None:
                continue

            old_personality = agent.personality_weights.copy()
            new_personality = {}

            for criterion in URBAN_CRITERIA:

                current_value = old_personality[criterion]
                original_value = original_personality[criterion]

                new_personality[criterion] = (
                    current_value
                    + differentiation_rate
                    * (original_value - current_value)
                )

            new_personality = self._normalize_weights(
                new_personality
            )

            if self._weights_changed(
                old_personality,
                new_personality,
            ):
                agent.personality_weights = new_personality
                agent.belief_weights = new_personality.copy() # Keep belief state aligned with the differentiated personality.
                changed_agent_ids.append(agent.agent_id)

        return changed_agent_ids

    #####################

    def step(
        self,
        agents: list[DistrictAgent],
    ) -> list[int]:
        """
        Perform one cultural-evolution round.

        During the convergence phase:
        - Each agent randomly selects one available neighbor.
        - The same pair cannot interact twice in the same round.
        - An agent may participate in multiple different interactions.
        - Beliefs update sequentially during interaction.
        - Resistance is applied once after all interactions.

        During the differentiation phase:
        - Normal influence/resistance is paused.
        - Agents move toward their original personalities.
        """

        self.cultural_round += 1

        # Save each agent's original personality once. These values stay
        # unchanged and act as identity anchors for differentiation.
        for agent in agents:
            if agent.agent_id not in self.initial_personalities:
                self.initial_personalities[agent.agent_id] = (
                    agent.personality_weights.copy()
                )

        self.social_transmission = []
        self.self_updates = []

        differentiation_rate = 0.0
        differentiated_agent_ids = []

        # ============================================================
        # CONVERGENCE PHASE
        # ============================================================

        if not self.differentiation_phase:

            interacted_pairs = set()
            influenced_agent_ids = set()

            # Randomize who gets the first opportunity to interact
            interaction_order = agents.copy()
            random.shuffle(interaction_order)

            for agent in interaction_order:

                neighbors = self.get_neighbors(
                    agent,
                    agents,
                )

                # Remove neighbors already paired with this agent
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

                # Randomly choose one neighboring agent
                selected_neighbor = random.choice(
                    available_neighbors
                )

                pair = frozenset({
                    agent.agent_id,
                    selected_neighbor.agent_id,
                })

                # Prevent this exact pair from interacting again
                interacted_pairs.add(pair)

                # Determine the main influencer
                if (
                    agent.influence_rate
                    >= selected_neighbor.influence_rate
                ):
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

                # Main influence:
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
                    # Update immediately so later interactions use
                    # the newest belief space
                    influencee.belief_weights = new_beliefs
                    influenced_agent_ids.add(
                        influencee.agent_id
                    )

                # Reverse influence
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

            # Apply resistance only after ALL interactions finish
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

            # --------------------------------------------------------
            # Check whether convergence phase should end
            # --------------------------------------------------------

            convergence_before = self.compute_convergence(
                agents
            )

            convergence_after = convergence_before

            if (
                convergence_before
                >= self.differentiation_threshold
            ):
                self.differentiation_phase = True
                self.differentiation_rounds = 0

        # ============================================================
        # DIFFERENTIATION PHASE
        # ============================================================

        else:

            # Measure convergence before differentiation.
            convergence_before = self.compute_convergence(
                agents
            )

            self.differentiation_rounds += 1

            # Slowly increase differentiation strength over the first
            # 10 differentiation rounds, then keep it at the maximum.
            growth = min(
                self.differentiation_rounds / 10.0,
                1.0,
            )

            differentiation_rate = (
                self.max_differentiation_rate
                * growth
            )

            differentiated_agent_ids = self.apply_differentiation(
                agents,
                differentiation_rate,
            )

            for agent_id in differentiated_agent_ids:
                if agent_id not in self.self_updates:
                    self.self_updates.append(agent_id)

            convergence_after = self.compute_convergence(
                agents
            )

            # --------------------------------------------------------
            # Check whether differentiation phase should end
            # --------------------------------------------------------

            if (
                self.differentiation_phase
                and convergence_after <= self.convergence_threshold
            ):
                self.differentiation_phase = False
                self.differentiation_rounds = 0

        # ============================================================
        # Verbose output
        # ============================================================

        if self.verbose:

            print()
            print("=" * 90)
            print(
                f"CULTURAL EVOLUTION - ROUND "
                f"{self.cultural_round}"
            )
            print("=" * 90)

            print(
                f"Convergence before differentiation: "
                f"{convergence_before:.6f}"
            )

            print(
                f"Differentiation threshold: "
                f"{self.differentiation_threshold}"
            )

            print(
                f"Convergence threshold: "
                f"{self.convergence_threshold}"
            )

            print(
                f"Differentiation phase active: "
                f"{self.differentiation_phase}"
            )

            print(
                f"Differentiation rounds since activation: "
                f"{self.differentiation_rounds}"
            )

            print(
                f"Differentiation rate: "
                f"{differentiation_rate:.6f}"
            )

            print(
                f"Differentiated agents: "
                f"{differentiated_agent_ids}"
            )

            print(
                f"Convergence after differentiation: "
                f"{convergence_after:.6f}"
            )

            print(
                f"Changed agents this round: "
                f"{self.self_updates}"
            )

            print(
                "\nAgent personalities after cultural evolution:"
            )

            for agent in agents:

                weights = agent.personality_weights

                print(
                    f"  Agent {agent.agent_id} "
                    f"({agent.agent_type}): "
                    f"E={weights['E']:.4f}  "
                    f"P={weights['P']:.4f}  "
                    f"A={weights['A']:.4f}  "
                    f"L={weights['L']:.4f}  "
                    f"S={weights['S']:.4f}"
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