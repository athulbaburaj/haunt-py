"""
Statistical Utilities for Analysis Modules

Provides confidence intervals, significance testing, and other statistical functions
to improve the accuracy and reliability of insights.
"""

import math
from typing import Optional, Tuple
from scipy import stats
import numpy as np


def calculate_confidence_interval(
    successes: int,
    total: int,
    confidence_level: float = 0.95
) -> Tuple[float, float]:
    """
    Calculate Wilson score confidence interval for a proportion.
    
    More accurate than normal approximation for small sample sizes.
    
    Args:
        successes: Number of successes
        total: Total number of trials
        confidence_level: Confidence level (default 0.95 for 95% CI)
        
    Returns:
        Tuple of (lower_bound, upper_bound)
    """
    if total == 0:
        return (0.0, 0.0)
    
    p = successes / total
    z = stats.norm.ppf((1 + confidence_level) / 2)
    
    denominator = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / denominator
    margin = z * math.sqrt((p * (1 - p) / total + z**2 / (4 * total**2))) / denominator
    
    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)
    
    return (lower, upper)


def format_percentage_with_confidence(
    successes: int,
    total: int,
    confidence_level: float = 0.95,
    min_sample_size: int = 10
) -> dict:
    """
    Format a percentage with confidence interval and sample size warning.
    
    Args:
        successes: Number of successes
        total: Total number of trials
        confidence_level: Confidence level for CI
        min_sample_size: Minimum sample size for reliable estimates
        
    Returns:
        Dict with percentage, CI, and confidence flags
    """
    if total == 0:
        return {
            'percentage': 0.0,
            'sample_size': 0,
            'confidence': 'no_data',
            'ci_lower': 0.0,
            'ci_upper': 0.0,
        }
    
    percentage = successes / total
    ci_lower, ci_upper = calculate_confidence_interval(successes, total, confidence_level)
    
    # Determine confidence level
    if total < 5:
        confidence = 'very_low'
    elif total < min_sample_size:
        confidence = 'low'
    else:
        confidence = 'sufficient'
    
    return {
        'percentage': round(percentage, 3),
        'sample_size': total,
        'confidence': confidence,
        'ci_lower': round(ci_lower, 3),
        'ci_upper': round(ci_upper, 3),
        'display': f"{percentage:.1%} (n={total})" if total < min_sample_size else f"{percentage:.1%}",
    }


def chi_square_test(
    observed_freq: list,
    expected_freq: Optional[list] = None
) -> dict:
    """
    Perform chi-square test for pattern detection.
    
    Tests whether observed frequencies differ significantly from expected.
    
    Args:
        observed_freq: List of observed frequencies
        expected_freq: List of expected frequencies (uniform if None)
        
    Returns:
        Dict with test results including p-value and significance
    """
    observed = np.array(observed_freq)
    
    if expected_freq is None:
        # Uniform distribution
        expected = np.full_like(observed, observed.sum() / len(observed), dtype=float)
    else:
        expected = np.array(expected_freq, dtype=float)
    
    # Need at least 5 expected in each category for valid test
    if np.any(expected < 5):
        return {
            'significant': False,
            'p_value': None,
            'chi_square': None,
            'warning': 'Sample size too small for reliable chi-square test',
        }
    
    chi2, p_value = stats.chisquare(observed, expected)
    
    return {
        'significant': p_value < 0.05,
        'p_value': round(p_value, 4),
        'chi_square': round(chi2, 4),
        'interpretation': 'Pattern is statistically significant' if p_value < 0.05 else 'No significant pattern detected',
    }


def apply_recency_weights(
    values: list,
    weights_type: str = 'exponential',
    decay_factor: float = 0.95
) -> np.ndarray:
    """
    Apply recency weighting to a list of values.
    
    More recent values get higher weights.
    
    Args:
        values: List of values (oldest first)
        weights_type: 'exponential' or 'linear'
        decay_factor: Decay factor for exponential weighting (0-1)
        
    Returns:
        Array of weights (same length as values)
    """
    n = len(values)
    if n == 0:
        return np.array([])
    
    if weights_type == 'exponential':
        # Exponential decay: most recent gets weight 1, older get exponentially less
        weights = np.array([decay_factor ** (n - 1 - i) for i in range(n)])
    elif weights_type == 'linear':
        # Linear: weights from 1 to n
        weights = np.arange(1, n + 1, dtype=float)
    else:
        # Uniform (no recency bias)
        weights = np.ones(n)
    
    # Normalize weights to sum to n (so weighted mean has same scale as unweighted)
    weights = weights * (n / weights.sum())
    
    return weights


def weighted_percentage(
    successes: list,
    totals: list,
    weights: Optional[np.ndarray] = None
) -> float:
    """
    Calculate weighted percentage from multiple observations.
    
    Args:
        successes: List of success counts
        totals: List of total counts
        weights: Optional weights for each observation
        
    Returns:
        Weighted percentage
    """
    successes = np.array(successes)
    totals = np.array(totals)
    
    if weights is None:
        weights = np.ones(len(successes))
    
    # Weighted average of proportions
    proportions = successes / np.maximum(totals, 1)
    weighted_sum = np.sum(proportions * weights * totals)
    total_weighted = np.sum(weights * totals)
    
    if total_weighted == 0:
        return 0.0
    
    return weighted_sum / total_weighted


def filter_noise(
    data: dict,
    min_sample_size: int,
    value_key: str = 'count'
) -> dict:
    """
    Filter out noisy data points with insufficient sample size.
    
    Args:
        data: Dict mapping keys to dicts with counts
        min_sample_size: Minimum sample size to keep
        value_key: Key in nested dict containing the count
        
    Returns:
        Filtered dict
    """
    filtered = {}
    
    for key, value in data.items():
        if isinstance(value, dict):
            count = value.get(value_key, 0)
        else:
            count = value
        
        if count >= min_sample_size:
            filtered[key] = value
    
    return filtered


def calculate_sample_size_for_pattern(
    expected_frequency: float,
    confidence_level: float = 0.95,
    margin_of_error: float = 0.1
) -> int:
    """
    Calculate required sample size to detect a pattern with given confidence.
    
    Args:
        expected_frequency: Expected proportion (0-1)
        confidence_level: Desired confidence level
        margin_of_error: Acceptable margin of error
        
    Returns:
        Required sample size
    """
    z = stats.norm.ppf((1 + confidence_level) / 2)
    p = expected_frequency
    
    # Sample size formula for proportion
    n = (z**2 * p * (1 - p)) / (margin_of_error**2)
    
    return int(math.ceil(n))


def is_statistically_significant_difference(
    group1_successes: int,
    group1_total: int,
    group2_successes: int,
    group2_total: int,
    alpha: float = 0.05
) -> dict:
    """
    Test if two proportions are significantly different using two-proportion z-test.
    
    Args:
        group1_successes: Successes in group 1
        group1_total: Total in group 1
        group2_successes: Successes in group 2
        group2_total: Total in group 2
        alpha: Significance level
        
    Returns:
        Dict with test results
    """
    if group1_total == 0 or group2_total == 0:
        return {
            'significant': False,
            'p_value': None,
            'warning': 'Insufficient data',
        }
    
    p1 = group1_successes / group1_total
    p2 = group2_successes / group2_total
    
    # Pooled proportion
    p_pool = (group1_successes + group2_successes) / (group1_total + group2_total)
    
    # Standard error
    se = math.sqrt(p_pool * (1 - p_pool) * (1/group1_total + 1/group2_total))
    
    if se == 0:
        return {
            'significant': False,
            'p_value': 1.0,
            'difference': 0.0,
        }
    
    # Z-score
    z = (p1 - p2) / se
    
    # Two-tailed p-value
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    
    return {
        'significant': p_value < alpha,
        'p_value': round(p_value, 4),
        'z_score': round(z, 4),
        'difference': round(p1 - p2, 3),
        'interpretation': f"Group 1 ({p1:.1%}) vs Group 2 ({p2:.1%}): {'Significant' if p_value < alpha else 'Not significant'} difference",
    }
