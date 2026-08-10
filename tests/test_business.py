from ivr_resolution.business import estimate_impact


def test_default_business_case_is_8_16_million() -> None:
    impact = estimate_impact()

    assert impact.projected_aht_minutes == 7.65
    assert impact.annual_hours_saved == 340_000
    assert impact.annual_benefit_usd == 8_160_000
    assert round(impact.productivity_capacity_gain_percent, 2) == 11.11

