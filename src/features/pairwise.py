"""Causal relationship features for two timestamp-aligned return series."""

import pandas as pd


def pairwise_features(target: pd.Series, partner: pd.Series, window: int = 48) -> pd.DataFrame:
    """Calculate spread, correlation, one-step lag correlation, and target beta."""
    if window < 2:
        raise ValueError("window must be at least 2.")
    aligned = pd.concat([target.rename("target"), partner.rename("partner")], axis=1).sort_index()
    target_return = aligned["target"]
    partner_return = aligned["partner"]
    covariance = target_return.rolling(window, min_periods=window).cov(partner_return)
    variance = partner_return.rolling(window, min_periods=window).var().replace(0, float("nan"))
    return pd.DataFrame({
        "return_spread": target_return - partner_return,
        "rolling_correlation": target_return.rolling(window, min_periods=window).corr(partner_return),
        "lagged_correlation": target_return.rolling(window, min_periods=window).corr(partner_return.shift(1)),
        "target_beta": covariance / variance,
    })
