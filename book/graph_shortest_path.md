---
title: Graph Shortest Paths
subtitle: Finding the cheapest route with BFS, Dijkstra, Bellman–Ford, and Floyd–Warshall
description: Watch BFS, Dijkstra's algorithm, Bellman–Ford, and Floyd–Warshall find the cheapest paths through a weighted graph.
---

When every edge has the same weight, breadth-first search already finds shortest paths. Dijkstra's algorithm handles non-negative weights by always settling the closest unsettled node, in $O((n + m) \log n)$ time with a heap. Bellman–Ford relaxes every edge $n - 1$ times, which takes $O(nm)$ time but also works with negative weights. Floyd–Warshall finds the distance between every two nodes in $O(n^3)$ time. It allows paths through one more node in each round, and keeps the distances in a table.

<iframe src="/embed/shortest_path.html" title="Shortest Path Visualizer"></iframe>
