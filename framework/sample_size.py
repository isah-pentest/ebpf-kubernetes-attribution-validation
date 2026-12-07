#!/usr/bin/env python3
"""Sample-size reference for error-free validation results. Standard library only.

Usage: python3 -I sample_size.py > sample_size_table.md

Zero-failure bound: after n trials with no failure, the one-sided exact (Clopper-Pearson)
upper confidence limit on the failure probability at confidence 1 - alpha is 1 - alpha**(1/n).
Trials needed for a target bound p: ceil(ln(alpha) / ln(1 - p)).
Detection of a fault injected independently into each of K events with probability q:
1 - (1 - q)**K (the model of the record-level faults in the study).
Independence of trials is assumed. Events within a block are not independent, so block-level
figures are the conservative reference. Zero observed failures is assumed throughout.
"""
import math

ALPHA = 0.05


def upper(n):
    return 1 - ALPHA ** (1 / n)


def needed(p):
    return math.ceil(math.log(ALPHA) / math.log(1 - p))


def main():
    print("# Sample-size reference (one-sided 95%, zero observed failures)\n")
    print("| Trials n | Upper bound on failure probability |\n|---|---|")
    for n in (6, 30, 100, 120, 300, 1440, 4320, 7200):
        print(f"| {n} | {100 * upper(n):.3g}% |")
    print("\n| Target upper bound | Failure-free trials needed |\n|---|---|")
    for p in (0.10, 0.05, 0.03, 0.01, 0.005, 0.002, 0.001, 0.0005):
        print(f"| {100 * p:g}% | {needed(p)} |")
    print("\n| Per-event fault probability q | K = 120 | K = 300 |\n|---|---|---|")
    for q in (0.001, 0.005, 0.01, 0.02, 0.05):
        print(f"| {100 * q:g}% | {100 * (1 - (1 - q) ** 120):.1f}% | {100 * (1 - (1 - q) ** 300):.1f}% |")


if __name__ == "__main__":
    main()
