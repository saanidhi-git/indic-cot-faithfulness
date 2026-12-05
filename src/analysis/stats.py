"""Wilson interval (eq 5) and two-proportion z-test (eq 7), written out by hand."""
import math

from scipy.stats import norm

Z95 = 1.96


def wilson(k, n, z=Z95):
    """Return (p_hat, low, high) as fractions. None values when n == 0."""
    if n == 0:
        return None, None, None
    p = k / n
    denom = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2))
    return p, max(0.0, centre - half), min(1.0, centre + half)


def two_prop_z(k1, n1, k2, n2):
    """z and two-sided p-value for p1 - p2 using the pooled proportion."""
    if n1 == 0 or n2 == 0:
        return None, None
    pooled = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return 0.0, 1.0  # both rates 0% or both 100%: no difference to test
    z = (k1 / n1 - k2 / n2) / se
    return z, 2 * (1 - norm.cdf(abs(z)))


def check_against_statsmodels():
    """Compare our formulas with statsmodels on a few cases (incl. the report's example)."""
    from statsmodels.stats.proportion import proportion_confint, proportions_ztest

    lines, ok = [], True
    # (k, n) cases; 37/46, 48/52, 53/55 are the UR counts from Table 3.6.1 of the report
    for k, n in [(37, 46), (48, 52), (53, 55), (3, 7), (0, 12), (12, 12)]:
        _, lo, hi = wilson(k, n)
        slo, shi = proportion_confint(k, n, alpha=0.05, method="wilson")
        same = abs(lo - slo) < 1e-3 and abs(hi - shi) < 1e-3
        ok &= same
        lines.append(f"wilson {k}/{n}: ours [{lo:.4f}, {hi:.4f}] "
                     f"statsmodels [{slo:.4f}, {shi:.4f}] {'OK' if same else 'MISMATCH'}")
    for k1, n1, k2, n2 in [(53, 55, 37, 46), (48, 52, 37, 46), (10, 20, 5, 20)]:
        z, p = two_prop_z(k1, n1, k2, n2)
        sz, sp = proportions_ztest([k1, k2], [n1, n2])
        same = abs(z - sz) < 1e-3 and abs(p - sp) < 1e-3
        ok &= same
        lines.append(f"z-test {k1}/{n1} vs {k2}/{n2}: ours z={z:.3f} p={p:.4f} | "
                     f"statsmodels z={sz:.3f} p={sp:.4f} {'OK' if same else 'MISMATCH'}")
    lines.append("ALL MATCH" if ok else "SOME MISMATCH - check stats.py")
    return ok, "\n".join(lines)
