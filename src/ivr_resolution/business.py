from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class BusinessImpact:
    baseline_aht_minutes: float
    projected_aht_minutes: float
    baseline_fcr_percent: float
    projected_fcr_percent: float
    annual_hours_saved: float
    annual_benefit_usd: float
    productivity_capacity_gain_percent: float
    additional_first_call_resolutions: float

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def estimate_impact(
    annual_calls: int = 24_000_000,
    average_handle_minutes: float = 8.5,
    aht_reduction_percent: float = 10.0,
    agent_cost_per_hour: float = 24.0,
    baseline_fcr_percent: float = 70.0,
    projected_fcr_lift_points: float = 2.0,
) -> BusinessImpact:
    reduction = aht_reduction_percent / 100
    saved_hours = annual_calls * average_handle_minutes * reduction / 60
    return BusinessImpact(
        baseline_aht_minutes=average_handle_minutes,
        projected_aht_minutes=average_handle_minutes * (1 - reduction),
        baseline_fcr_percent=baseline_fcr_percent,
        projected_fcr_percent=baseline_fcr_percent + projected_fcr_lift_points,
        annual_hours_saved=saved_hours,
        annual_benefit_usd=saved_hours * agent_cost_per_hour,
        productivity_capacity_gain_percent=(1 / (1 - reduction) - 1) * 100,
        additional_first_call_resolutions=annual_calls * projected_fcr_lift_points / 100,
    )
