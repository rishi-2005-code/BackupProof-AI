from collections import defaultdict
from backend.engine.digital_twin import build_digital_twin


def calculate_independence(plan="baseline"):
    twin = build_digital_twin(plan)

    commitments = defaultdict(float)
    declared = 0

    for edge in twin["edges"]:
        amount = edge["requested"]

        if amount > 0:
            commitments[edge["target"]] += amount
            declared += 1

    total = sum(commitments.values())

    shares = {
        provider: amount / total
        for provider, amount in commitments.items()
    } if total else {}

    concentration = sum(
        share ** 2 for share in shares.values()
    )

    effective = (
        1 / concentration if concentration else 0
    )

    score = (
        100 * effective / declared
        if declared else 0
    )

    return {
        "plan": plan,
        "data_type": "synthetic",
        "declared_arrangements": declared,
        "distinct_providers": len(commitments),
        "effective_providers": round(effective, 2),
        "concentration_index": round(concentration, 4),
        "independence_score": round(score, 2),
        "provider_shares": {
            key: round(value * 100, 2)
            for key, value in shares.items()
        },
        "methodology": "Inverse Herfindahl concentration index",
        "limitation": (
            "Provider diversity proxy; does not establish "
            "independent operations or failure probabilities."
        )
    }
