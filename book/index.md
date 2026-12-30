---
title: Algorithms Visualized
site:
  hide_outline: false
---

> An algorithm must be seen to be believed.
>
> — [Donald Knuth](https://en.wikipedia.org/wiki/Donald_Knuth)

Interactive notebooks that animate classic algorithms and data structures step by step, right in your browser. Edit the code, change the input, and watch how each algorithm responds. Happy Learning - Gavin H

[![GitHub stars](https://img.shields.io/github/stars/gavinkhung/algorithms-visualized?style=social)](https://github.com/gavinkhung/algorithms-visualized)
[![GitHub forks](https://img.shields.io/github/forks/gavinkhung/algorithms-visualized?style=social)](https://github.com/gavinkhung/algorithms-visualized)

## Array Sorting

We begin our journey with a simple problem: how to sort an array of numbers. Through different implementations, we learn that algorithms can be quantitatively measured by their time and space complexity with Big O notation. We start with the naive approach and then turn to different strategies, like divide and conquer, randomness, and clever data structures, to go from $O(n^2)$ down to $O(n \log n)$.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /array-sorting/?algorithm=selection-sort
:header: **Selection Sort**

![Selection sort](./gifs/array_sorting_selection_sort.gif)
:::

:::{card}
:link: /array-sorting/?algorithm=insertion-sort
:header: **Insertion Sort**

![Insertion sort](./gifs/array_sorting_insertion_sort.gif)
:::

:::{card}
:link: /array-sorting/?algorithm=merge-sort
:header: **Merge Sort**

![Merge sort](./gifs/array_sorting_merge_sort.gif)
:::

:::{card}
:link: /array-sorting/?algorithm=quicksort
:header: **Quicksort**

![Quicksort](./gifs/array_sorting_quicksort.gif)
:::

:::{card}
:link: /array-sorting/?algorithm=heapsort
:header: **Heapsort**

![Heapsort](./gifs/array_sorting_heapsort.gif)
:::

::::

## Array Search

We continue our journey with another problem: searching for an element in an array. Through this process, we understand the tradeoff and balancing act between complexity and efficiency of algorithms. A linear scan checks every element in $O(n)$ time without any constraints, while binary search requires a sorted order to halve the search space each step, for $O(\log n)$ time. Quickselect borrows quicksort's partitioning to find the $k$-th smallest element in expected $O(n)$ time, without sorting at all.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /array-search/?algorithm=linear-scan
:header: **Linear Scan**

![Linear scan](./gifs/array_search_linear_scan.gif)
:::

:::{card}
:link: /array-search/?algorithm=binary-search
:header: **Binary Search**

![Binary search](./gifs/array_search_binary_search.gif)
:::

:::{card}
:link: /array-search/?algorithm=quickselect
:header: **Quickselect**

![Quickselect](./gifs/array_search_quickselect.gif)
:::

::::

## Recursion

Merge sort and quicksort solve a problem by splitting it into smaller ones. Drawing every call as a tree shows where the $O(n \log n)$ comes from: each level holds at most $n$ elements, and there are about $\log_2 n$ levels when the splits are even.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /recursion/?algorithm=merge-sort-calls
:header: **Merge Sort Calls**

![Merge sort calls](./gifs/recursion_merge_sort_calls.gif)
:::

:::{card}
:link: /recursion/?algorithm=quicksort-calls
:header: **Quicksort Calls**

![Quicksort calls](./gifs/recursion_quicksort_calls.gif)
:::

::::

## Hash Tables

Now, let's focus more on using data structures with algorithms. Can we search faster than $O(\log n)$? By giving up order, hash tables find, insert, and delete in expected $O(1)$ time using the concept of hash functions to calculate an index in an array. There is no free lunch, so we have to handle collisions.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /hashing/?algorithm=separate-chaining
:header: **Separate Chaining**

![Separate chaining](./gifs/hashing_separate_chaining.gif)
:::

:::{card}
:link: /hashing/?algorithm=linear-probing
:header: **Linear Probing**

![Linear probing](./gifs/hashing_linear_probing.gif)
:::

:::{card}
:link: /hashing/?algorithm=linear-probing-delete
:header: **Linear Probing + Delete**

![Linear probing with deletion](./gifs/hashing_linear_probing_delete.gif)
:::

::::

## Tree Search

Now, let's consider alternative data structures. Recall that there is a trade-off between simplicity and efficiency. Although arrays give you $O(1)$ access to any element by its index, inserting an element requires shifting everything after it, which takes $O(n)$ time. Trees avoid this by linking nodes with pointers, so a new node can be attached without moving the others.

In other words, sorted arrays are fast to search but slow to change, while trees keep data organized and still allow quick updates. Let's explore binary search trees, splay trees that move recent finds to the top, and heaps.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /tree-search/?algorithm=bst-search
:header: **BST Search**

![BST search](./gifs/tree_search_bst_search.gif)
:::

:::{card}
:link: /tree-search/?algorithm=splay-search
:header: **Splay Search**

![Splay search](./gifs/tree_search_splay_search.gif)
:::

:::{card}
:link: /tree-search/?algorithm=heap-search
:header: **Heap Search**

![Heap search](./gifs/tree_search_heap_search.gif)
:::

::::

## Tree Insertion

As we continue our investigation into trees, we see that most implementations rely on maintaining certain properties of the data structure. For example, a binary search tree requires every node in a node's left subtree to be smaller than it and every node in its right subtree to be larger. Insertion is where these properties are most visibly enforced.

However, ordering alone is not enough: a binary search tree is only fast if it stays balanced. Insert sorted keys and it becomes a linked list with $O(n)$ search. AVL trees and 2–3 trees rebalance as they go, guaranteeing $O(\log n)$ height.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /tree-insert/?algorithm=bst-insert
:header: **BST Insert**

![BST insert](./gifs/tree_insert_bst_insert.gif)
:::

:::{card}
:link: /tree-insert/?algorithm=avl-insert
:header: **AVL Insert**

![AVL insert](./gifs/tree_insert_avl_insert.gif)
:::

:::{card}
:link: /tree-insert/?algorithm=2-3-insert
:header: **2–3 Insert**

![2-3 insert](./gifs/tree_insert_2_3_insert.gif)
:::

::::

## Graph Traversal

We have now seen how data structures and algorithm design can be combined to solve problems. Many problems can be represented with a new data structure called a graph, which is a set of nodes connected by edges.

Let's begin our exploration by seeing how graphs can be traversed. On a graph with $n$ nodes and $m$ edges, depth-first and breadth-first search visit every node in $O(n + m)$ time, and they power topological sorting.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /graph-traversal/?algorithm=dfs
:header: **DFS**

![DFS](./gifs/graph_traversal_dfs.gif)
:::

:::{card}
:link: /graph-traversal/?algorithm=bfs
:header: **BFS**

![BFS](./gifs/graph_traversal_bfs.gif)
:::

:::{card}
:link: /graph-traversal/?algorithm=topological-sort
:header: **Topological Sort**

![Topological sort](./gifs/graph_traversal_topological_sort.gif)
:::

:::{card}
:link: /graph-traversal/?algorithm=strongly-connected-components
:header: **Strongly Connected Components**

![Strongly connected components](./gifs/graph_traversal_strongly_connected_components.gif)
:::

::::

## Graph Shortest Paths

The first graph problem we will dive into is finding the path between two nodes with the minimum total weight, where each edge can have a different weight. The challenge is that we can't simply brute force it by listing every possible path and picking the cheapest, since a graph can have exponentially many paths. Instead, we have to leverage other data structures and algorithms, each of which comes with its own constraints.

When every edge has the same weight, BFS still works. Dijkstra's algorithm handles non-negative weights by greedily settling the closest node in $O((n + m)\log n)$ time, and Bellman–Ford also handles negative weights in $O(nm)$ time.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /graph-shortest-path/?algorithm=dijkstra
:header: **Dijkstra**

![Dijkstra](./gifs/shortest_path_dijkstra.gif)
:::

:::{card}
:link: /graph-shortest-path/?algorithm=bellman-ford
:header: **Bellman-Ford**

![Bellman-Ford](./gifs/shortest_path_bellman_ford.gif)
:::

:::{card}
:link: /graph-shortest-path/?algorithm=bfs-unweighted
:header: **BFS (Unweighted)**

![BFS shortest path](./gifs/shortest_path_bfs_unweighted.gif)
:::

:::{card}
:link: /graph-shortest-path/?algorithm=floyd-warshall
:header: **Floyd-Warshall**

![Floyd-Warshall](./gifs/shortest_path_floyd_warshall.gif)
:::

::::

## Minimum Spanning Trees

Another problem to investigate with graphs is connecting every node as cheaply as possible. Given a weighted, connected graph, we want to choose $n - 1$ edges that link all $n$ nodes into a single tree with the minimum total weight. This tree is called a minimum spanning tree. Prim's algorithm grows a single tree outward from a starting node, while Kruskal's algorithm adds the cheapest remaining edges and uses a union-find to merge a forest of trees together. Both are greedy, and both are provably optimal.

::::{grid} 1 2 2 3
:class: text-center

:::{card}
:link: /mst/?algorithm=prim
:header: **Prim**

![Prim](./gifs/mst_prim.gif)
:::

:::{card}
:link: /mst/?algorithm=kruskal
:header: **Kruskal**

![Kruskal](./gifs/mst_kruskal.gif)
:::

::::

## Notes

My handwritten notes for each topic, with the derivations and proofs behind the visualizations.

Sorting

- [Selection Sort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/selection_sort.pdf)
- [Insertion Sort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/insertion_sort.pdf)
- [Merge Sort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/merge_sort.pdf)
- [Quicksort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/quick_sort.pdf)
- [Heapsort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/heap_sort.pdf)
- [Comparison Sorts](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/sorting/comparison_sorts.pdf)

Search

- [Quickselect](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/search/quick_select.pdf)

Hash Tables

- [Hash Tables](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/hash_table/hash_table.pdf)
- [Amortized Time](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/hash_table/amortized_time.pdf)
- [Potential Method](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/hash_table/potential_method.pdf)

Trees

- [Binary Search Trees](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/trees/binary_search_tree.pdf)
- [AVL Trees](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/trees/avl_tree.pdf)
- [2–3 Trees](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/trees/23_tree.pdf)
- [Splay Trees](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/trees/splay_tree.pdf)

Graphs

- [Topological Sort](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/topological_sort.pdf)
- [Tarjan's Strongly Connected Components](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/tarjans_connect_components.pdf)
- [Bellman–Ford and Dijkstra](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/bellman_ford_dijskstra.pdf)
- [Minimum Spanning Trees](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/minimum_spanning_tree.pdf)
- [Greedy Algorithms](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/greedy_algorithms.pdf)
- [Dynamic Programming](https://github.com/gavinkhung/algorithms-visualized/tree/main/notes/graphs/dynamic_programming.pdf)

## About the Book

While taking [CS161 Design and Analysis of Algorithms](https://web.stanford.edu/class/cs161/), I became very interested in analyzing the mathematical runtime of data structures and algorithms. I believe it is the perfect combination of probability, problem solving, and creativity.

I often found myself drawing out data structures and algorithms on paper to see how they worked. I wanted to create a tool that lets you easily visualize algorithms and even see how they change when you edit the code. Every chapter here is an interactive notebook that runs in your browser: pick an algorithm, step through it frame by frame, edit its code to see what changes, and download the animation. I hope it helps you build the same intuition that drawing them out gave me.

The source is on [GitHub](https://github.com/gavinkhung/algorithms-visualized).
