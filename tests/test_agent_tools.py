from ivr_agent.agent import calculate_business_impact, search_banking_sops


def test_sop_tool_returns_relevant_grounding_context() -> None:
    result = search_banking_sops("My debit card was stolen")

    assert result["results"][0]["id"] == "SOP-CARD-001"


def test_business_impact_tool_returns_default_benefit() -> None:
    result = calculate_business_impact()

    assert result["annual_benefit_usd"] == 8_160_000
