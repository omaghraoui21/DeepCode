import json
import sys

def load_matches(filepath):
    with open(filepath, 'r') as f:
        return json.load(f)

def get_match_outcomes(match):
    """Returns a list of (outcome_label, probability) sorted by probability desc."""
    outcomes = [('1', match['p1']), ('X', match['px']), ('2', match['p2'])]
    return sorted(outcomes, key=lambda x: x[1], reverse=True)

def calculate_grid_stats(matches, selection):
    """
    Calculate probability and cost of the current selection.
    selection: dict {match_id: [outcomes]}
    """
    prob = 1.0
    cost = 1

    for m in matches:
        m_id = m['id']
        selected_outcomes = selection[m_id]

        # Calculate probability for this match
        match_prob = sum(m[f'p{o.lower()}'] for o in selected_outcomes)
        prob *= match_prob

        # Calculate cost factor
        cost *= len(selected_outcomes)

    return prob, cost

def optimize_grid(matches, budget):
    # Initialize with best single for each match
    selection = {}
    for m in matches:
        outcomes = get_match_outcomes(m)
        selection[m['id']] = [outcomes[0][0]] # Best single

    current_prob, current_cost = calculate_grid_stats(matches, selection)

    print(f"Initial Grid: Cost={current_cost}, Prob={current_prob:.6f}")

    while True:
        best_upgrade = None
        best_score = -1

        for m in matches:
            m_id = m['id']
            current_outcomes = selection[m_id]

            if len(current_outcomes) >= 3:
                continue # Already a triple

            # Determine next outcome to add
            # We sort outcomes by probability, so we just take the next one in the sorted list
            sorted_outcomes = get_match_outcomes(m)
            # Filter out already selected
            remaining = [o for o in sorted_outcomes if o[0] not in current_outcomes]
            next_outcome = remaining[0] # The best remaining one

            # Calculate marginal gain
            # New prob for this match
            p_old = sum(m[f'p{o.lower()}'] for o in current_outcomes)
            p_new = p_old + next_outcome[1]

            prob_gain = current_prob * (p_new / p_old) - current_prob

            # New cost
            cost_factor_old = len(current_outcomes)
            cost_factor_new = cost_factor_old + 1
            cost_increase = current_cost * (cost_factor_new / cost_factor_old) - current_cost

            if current_cost + cost_increase > budget:
                continue

            score = prob_gain / cost_increase

            if score > best_score:
                best_score = score
                best_upgrade = (m_id, next_outcome[0], cost_increase)

        if best_upgrade:
            m_id, outcome, cost_inc = best_upgrade
            selection[m_id].append(outcome)
            current_cost += cost_inc # Approximate, better to recalc exact or keep int
            # Recalculate exact stats to avoid float drift
            current_prob, current_cost = calculate_grid_stats(matches, selection)
            print(f"Upgrading match {m_id}: Adding {outcome}. New Cost={current_cost}, Prob={current_prob:.6f}")
        else:
            break

    return selection, current_prob, current_cost

def main():
    matches_file = 'matches.json'
    output_file = 'results.json'
    budget = 100 # Default budget

    if len(sys.argv) > 1:
        try:
            budget = float(sys.argv[1])
        except ValueError:
            print("Usage: python promosport_optimizer.py [budget]")
            sys.exit(1)

    print(f"Optimization started with Budget={budget}")

    try:
        matches = load_matches(matches_file)
    except FileNotFoundError:
        print(f"Error: {matches_file} not found.")
        sys.exit(1)

    best_selection, final_prob, final_cost = optimize_grid(matches, budget)

    result = {
        "budget": budget,
        "cost": final_cost,
        "probability": final_prob,
        "grid": best_selection
    }

    with open(output_file, 'w') as f:
        json.dump(result, f, indent=4)

    print(f"Optimization complete. Results saved to {output_file}")
    print(f"Final Cost: {final_cost}")
    print(f"Winning Probability: {final_prob:.6f}")

if __name__ == "__main__":
    main()
