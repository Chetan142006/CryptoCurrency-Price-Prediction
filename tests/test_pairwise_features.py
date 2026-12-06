import numpy as np
import pandas as pd

from src.features.pairwise import pairwise_features


def test_pairwise_features_use_past_values_only():
    target = pd.Series([1., 2., 4., 3., 8.])
    partner = pd.Series([2., 4., 8., 6., 1.])
    before = pairwise_features(target, partner, window=3)
    partner.iloc[4] = 1000
    after = pairwise_features(target, partner, window=3)
    pd.testing.assert_frame_equal(before.iloc[:4], after.iloc[:4])
    assert np.isclose(before.loc[2, "rolling_correlation"], 1)
    assert np.isclose(before.loc[2, "target_beta"], 0.5)
