"""What-if senaryo motoru ve Monte Carlo simulasyonu."""

import numpy as np
import pandas as pd

from src.rent_optimization.optimizer import calculate_optimal_rent


def run_scenario(
    avg_revenue: float,
    current_fixed: float,
    current_share_pct: float,
    revenue_change_pct: float = 0.0,
    inflation_pct: float = 0.0,
) -> dict:
    """Tek kiraci icin senaryo analizi."""
    adjusted_revenue = avg_revenue * (1 + revenue_change_pct)
    adjusted_fixed = current_fixed * (1 + inflation_pct)

    return calculate_optimal_rent(
        avg_revenue=adjusted_revenue,
        current_fixed=adjusted_fixed,
        current_share_pct=current_share_pct,
    )


def monte_carlo_simulation(
    avg_revenue: float,
    current_fixed: float,
    current_share_pct: float,
    n_simulations: int = 1000,
    revenue_std: float = 0.15,
) -> pd.DataFrame:
    """Monte Carlo simulasyonu ile farkli kira yapilarinda beklenen gelir."""
    np.random.seed(42)

    results = []
    revenue_samples = np.random.normal(avg_revenue, avg_revenue * revenue_std, n_simulations)
    revenue_samples = np.maximum(revenue_samples, avg_revenue * 0.3)

    for rev in revenue_samples:
        # Mevcut yapi
        current_income = max(current_fixed, rev * current_share_pct)

        # Optimized yapi
        opt = calculate_optimal_rent(rev, current_fixed, current_share_pct)

        results.append({
            "simulated_revenue": rev,
            "current_structure_income": current_income,
            "optimized_structure_income": opt["expected_blended_income"],
        })

    df = pd.DataFrame(results)
    return df


def scenario_summary(mc_df: pd.DataFrame) -> dict:
    """Monte Carlo sonuclarinin ozeti."""
    return {
        "current_mean": mc_df["current_structure_income"].mean(),
        "current_std": mc_df["current_structure_income"].std(),
        "current_p5": mc_df["current_structure_income"].quantile(0.05),
        "current_p95": mc_df["current_structure_income"].quantile(0.95),
        "optimized_mean": mc_df["optimized_structure_income"].mean(),
        "optimized_std": mc_df["optimized_structure_income"].std(),
        "optimized_p5": mc_df["optimized_structure_income"].quantile(0.05),
        "optimized_p95": mc_df["optimized_structure_income"].quantile(0.95),
        "avg_improvement_pct": (
            (mc_df["optimized_structure_income"].mean() - mc_df["current_structure_income"].mean())
            / mc_df["current_structure_income"].mean()
        ),
    }
