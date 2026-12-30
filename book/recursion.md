---
title: Recursion
subtitle: How divide and conquer splits an array
description: Watch merge sort and quicksort call themselves on smaller parts of the array, drawn as a tree.
---

Merge sort always splits its part of the array in half, so its tree of calls has about $\log_2 n$ levels. The merges on one level handle at most $n$ elements in total, which gives $O(n \log n)$. Quicksort splits around a random pivot, so its tree is uneven. If the pivots are always the smallest or largest element, the tree is a chain with $n$ levels, and the time is $O(n^2)$. Quicksort's calls on fewer than two elements return at once and are not drawn.

<iframe src="/embed/recursion.html" title="Recursion Visualizer"></iframe>
