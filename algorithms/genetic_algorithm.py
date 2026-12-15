"""Manual Genetic Algorithm (GA) implementation for weekly study timetable generation."""

import random
import time

from services.timetable_service import (
    DAY_INDEX,
    build_session_variables,
    evaluate_timetable,
    get_valid_slots,
)


def _chromosome_to_assignment(chromosome, variables):
    """Decode a chromosome list of (day, slot) genes into {var_id: (day, slot)}."""
    return {variables[i]["var_id"]: chromosome[i] for i in range(len(variables))}


def _format_chromosome_preview(chromosome, variables, limit=3):
    """Format the first few genes of a chromosome for readable display."""
    parts = [f"{variables[i]['subject'][:12]}@{chromosome[i][0][:3]}" for i in range(min(limit, len(variables)))]
    suffix = " ..." if len(variables) > limit else ""
    return ", ".join(parts) + suffix


def _tournament_select(scored_population, rng, tournament_size=3):
    """Select one parent chromosome using tournament selection."""
    k = min(tournament_size, len(scored_population))
    competitors = rng.sample(scored_population, k)
    winner = max(competitors, key=lambda item: item["score"])
    return winner["chromosome"], winner["score"]


def _single_point_crossover(parent1, parent2, rng):
    """Perform single-point crossover between two parent chromosomes."""
    n = len(parent1)
    if n <= 1:
        return list(parent1), list(parent2), 0
    point = rng.randint(1, n - 1)
    child1 = parent1[:point] + parent2[point:]
    child2 = parent2[:point] + parent1[point:]
    return child1, child2, point


def _mutate_chromosome(chromosome, per_var_domains, mutation_rate, rng):
    """Mutate genes randomly according to mutation_rate, returning (new_chrom, mutation_count)."""
    mutated = list(chromosome)
    mutations = 0
    for i in range(len(mutated)):
        if rng.random() < mutation_rate:
            domain = per_var_domains[i]
            if len(domain) > 1:
                candidates = [slot for slot in domain if slot != mutated[i]]
                mutated[i] = rng.choice(candidates)
                mutations += 1
    return mutated, mutations


def run_genetic_algorithm(
    subjects,
    unavailable_slots=None,
    preferred_time="Evening (17:00 - 18:30)",
    max_consecutive_per_day=2,
    active_days=None,
    active_slots=None,
    population_size=14,
    generations=25,
    crossover_rate=0.85,
    mutation_rate=0.15,
    elitism_count=2,
    seed=42,
):
    """
    Evolve a weekly study timetable using a manual Genetic Algorithm.

    Steps implemented:
    1. Chromosome encoding (one (day, time_slot) gene per required study session)
    2. Initial population generation
    3. Fitness evaluation
    4. Tournament selection
    5. Single-point crossover
    6. Mutation
    7. Elitist survivor selection across generations
    """
    start_time = time.perf_counter()
    rng = random.Random(seed)
    variables = build_session_variables(subjects)
    valid_slots = get_valid_slots(unavailable_slots, active_days=active_days, active_slots=active_slots)

    if not variables or not valid_slots:
        return {
            "algorithm": "Genetic Algorithm (GA)",
            "final_assignment": {},
            "final_score": 0.0,
            "final_breakdown": {"is_valid": False},
            "is_valid": False,
            "initial_population_table": [],
            "generation_history": [],
            "sample_crossover_demo": None,
            "variables": variables,
            "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 4),
        }

    # Build per-gene allowed domains (respecting exam cutoff if possible, else fallback to valid_slots)
    per_var_domains = []
    for var in variables:
        cutoff_slots = [s for s in valid_slots if DAY_INDEX[s[0]] <= var["max_day_index"]]
        per_var_domains.append(cutoff_slots if cutoff_slots else valid_slots)

    def evaluate_chrom(chrom):
        assign = _chromosome_to_assignment(chrom, variables)
        score, breakdown = evaluate_timetable(
            assign,
            variables,
            unavailable_slots=unavailable_slots,
            preferred_time=preferred_time,
            max_consecutive_per_day=max_consecutive_per_day,
        )
        return {"chromosome": chrom, "assignment": assign, "score": score, "breakdown": breakdown}

    # Step 1 & 2: Create initial population
    population = [
        [rng.choice(per_var_domains[i]) for i in range(len(variables))]
        for _ in range(max(4, int(population_size)))
    ]
    scored = [evaluate_chrom(chrom) for chrom in population]
    scored.sort(key=lambda x: x["score"], reverse=True)

    initial_population_table = [
        {
            "Candidate": f"Chrom #{idx + 1}",
            "Fitness Score": item["score"],
            "Conflicts": item["breakdown"]["conflicts"],
            "Valid?": "Yes" if item["breakdown"]["is_valid"] else "No",
            "Sample Genes": _format_chromosome_preview(item["chromosome"], variables),
        }
        for idx, item in enumerate(scored[:10])
    ]

    generation_history = []
    sample_crossover_demo = None

    for gen in range(1, int(generations) + 1):
        scores_only = [item["score"] for item in scored]
        best_item = scored[0]

        # Elitism: carry top performers directly into the next generation
        keep = min(elitism_count, len(scored))
        next_population = [list(scored[i]["chromosome"]) for i in range(keep)]

        crossovers_done = 0
        mutations_done = 0
        parent_pairs_preview = []

        while len(next_population) < len(population):
            p1, s1 = _tournament_select(scored, rng)
            p2, s2 = _tournament_select(scored, rng)
            parent_pairs_preview.append(f"({s1}, {s2})")

            if rng.random() < crossover_rate:
                c1, c2, cx_point = _single_point_crossover(p1, p2, rng)
                crossovers_done += 1
            else:
                c1, c2, cx_point = list(p1), list(p2), 0

            c1_mut, m1 = _mutate_chromosome(c1, per_var_domains, mutation_rate, rng)
            c2_mut, m2 = _mutate_chromosome(c2, per_var_domains, mutation_rate, rng)
            mutations_done += m1 + m2

            if sample_crossover_demo is None and cx_point > 0:
                sample_crossover_demo = {
                    "generation": gen,
                    "parent_1_preview": _format_chromosome_preview(p1, variables, limit=5),
                    "parent_2_preview": _format_chromosome_preview(p2, variables, limit=5),
                    "crossover_point": cx_point,
                    "child_1_preview": _format_chromosome_preview(c1, variables, limit=5),
                    "mutated_child_1_preview": _format_chromosome_preview(c1_mut, variables, limit=5),
                }

            next_population.append(c1_mut)
            if len(next_population) < len(population):
                next_population.append(c2_mut)

        generation_history.append(
            {
                "Generation": gen,
                "Best Fitness": best_item["score"],
                "Average Fitness": round(sum(scores_only) / len(scores_only), 2),
                "Worst Fitness": min(scores_only),
                "Best Conflicts": best_item["breakdown"]["conflicts"],
                "Valid Best?": "Yes" if best_item["breakdown"]["is_valid"] else "No",
                "Crossovers": crossovers_done,
                "Mutations": mutations_done,
                "Sample Parent Scores": ", ".join(parent_pairs_preview[:3]),
            }
        )

        population = next_population
        scored = [evaluate_chrom(chrom) for chrom in population]
        scored.sort(key=lambda x: x["score"], reverse=True)

    best_final = scored[0]
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 4)

    return {
        "algorithm": "Genetic Algorithm (GA)",
        "final_assignment": best_final["assignment"],
        "final_score": best_final["score"],
        "final_breakdown": best_final["breakdown"],
        "is_valid": best_final["breakdown"]["is_valid"],
        "initial_population_table": initial_population_table,
        "generation_history": generation_history,
        "sample_crossover_demo": sample_crossover_demo,
        "variables": variables,
        "execution_time_ms": elapsed_ms,
    }
