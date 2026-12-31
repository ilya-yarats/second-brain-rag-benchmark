"""Planning sensitivity for the paired unsupported-delivery test, no model data."""
from math import comb


def binom(n, p):
    return [comb(n, i) * p**i * (1-p)**(n-i) for i in range(n+1)]


def exact(a, b):
    """Two-sided exact sign test of symmetry on discordant pairs."""
    return min(1., 2*sum(comb(a+b, k) for k in range(min(a, b)+1)) / 2**(a+b))


def power(n, prevented, introduced):
    """Integrate the exact test over the total discordant count."""
    p = prevented + introduced
    result = 0.
    for diff, weight in enumerate(binom(n, p)):
        if weight < 1e-15:
            continue
        for gained, prob in enumerate(binom(diff, introduced/p)):
            if exact(gained, diff-gained) <= .05 and gained < diff/2:
                result += weight*prob
    return result


if __name__ == "__main__":
    for a, b in [(0.0225, 0.), (.0325, .01), (.045, .0225)]:
        print(500, a, b, round(power(500, a, b), 5))
