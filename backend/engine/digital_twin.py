import networkx as nx


def build_digital_twin(plan="baseline"):
    if plan not in {"baseline", "improved"}:
        raise ValueError("Unknown plan")

    graph = nx.DiGraph()

    departments = [
        {"id": "dept_a", "label": "Department A", "demand": 40},
        {"id": "dept_b", "label": "Department B", "demand": 40}
    ]

    providers = [
        {"id": "provider_a", "label": "Service Provider A", "capacity": 50},
        {"id": "provider_b", "label": "Service Provider B", "capacity": 40}
    ]

    for department in departments:
        graph.add_node(
            department["id"],
            label=department["label"],
            kind="department",
            demand=department["demand"]
        )

    for provider in providers:
        graph.add_node(
            provider["id"],
            label=provider["label"],
            kind="provider",
            capacity=provider["capacity"]
        )

    graph.add_edge("dept_a", "provider_a", requested=40)

    second_provider = (
        "provider_a" if plan == "baseline" else "provider_b"
    )

    graph.add_edge("dept_b", second_provider, requested=40)

    findings = []
    total_covered = 0
    total_demand = sum(d["demand"] for d in departments)

    for provider in providers:
        provider_id = provider["id"]

        commitments = sum(
            edge["requested"]
            for _, _, edge in graph.in_edges(provider_id, data=True)
        )

        capacity = provider["capacity"]
        covered = min(commitments, capacity)
        shortfall = max(0, commitments - capacity)

        total_covered += covered

        graph.nodes[provider_id]["committed"] = commitments
        graph.nodes[provider_id]["shortfall"] = shortfall

        if shortfall > 0:
            findings.append({
                "type": "overlapping_commitments",
                "provider": provider["label"],
                "requested": commitments,
                "available": capacity,
                "shortfall": shortfall
            })

    coverage = round(100 * total_covered / total_demand, 2)

    return {
        "facility": "Demo District Hospital",
        "data_type": "synthetic",
        "plan": plan,
        "unit": "appointment slots per day",
        "nodes": [
            {"id": node, **attributes}
            for node, attributes in graph.nodes(data=True)
        ],
        "edges": [
            {
                "id": f"{source}-{target}",
                "source": source,
                "target": target,
                **attributes
            }
            for source, target, attributes in graph.edges(data=True)
        ],
        "summary": {
            "declared_demand": total_demand,
            "covered_capacity": total_covered,
            "capacity_shortfall": total_demand - total_covered,
            "coverage_percent": coverage
        },
        "findings": findings
    }
