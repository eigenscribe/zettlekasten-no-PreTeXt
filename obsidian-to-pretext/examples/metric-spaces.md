---
title: Metric Spaces
tags: [analysis, metric-spaces, topology]
aliases: [Metric Space, Distance Function]
---

# Metric Spaces

A **metric space** provides a rigorous way to measure distance between points.

## Definition

A metric space is a pair $(X, d)$ where $d: X \times X \to \mathbb{R}$ satisfies:

1. $d(x, y) \geq 0$ (non-negativity)
2. $d(x, y) = 0 \iff x = y$ (identity)
3. $d(x, y) = d(y, x)$ (symmetry)
4. $d(x, z) \leq d(x, y) + d(y, z)$ (triangle inequality)

## Connection to Topology

Every metric space naturally induces a topology. See [[Introduction to Topology]] for the general framework.

The metric topology is defined by taking open balls as a basis:

$$B_r(x) = \{y \in X : d(x, y) < r\}$$

## Examples

- Euclidean metric: $d(x, y) = \sqrt{\sum_{i=1}^{n} (x_i - y_i)^2}$
- Discrete metric: $d(x, y) = \begin{cases} 0 & x = y \\ 1 & x \neq y \end{cases}$

## See Also

- [[Continuous Functions]] - Defined using $\varepsilon$-$\delta$ in metric spaces
- [[Convergence of Sequences]] - Sequence limits in metric spaces
