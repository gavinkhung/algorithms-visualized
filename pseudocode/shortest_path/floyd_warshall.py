def run(graph, start):
    # Finds the distance between every two nodes, so `start` is not used.
    names = graph.nodes
    D = [[float("inf")] * len(names) for name in names]
    for i in range(len(names)):
        D[i][i] = 0
        for edge in graph.Out(names[i]):
            D[i][names.index(edge.dst)] = edge.weight
    yield from improve(names, D, len(names))


def improve(names, D, n):
    for k in range(n):
        # Paths may now also go through this node.
        node = names[k]
        i = j = None
        done = {(k, x) for x in range(n)} | {(x, k) for x in range(n)}
        yield "allow paths through " + node
        for i in range(n):
            for j in range(n):
                if D[i][k] + D[k][j] < D[i][j]:
                    D[i][j] = D[i][k] + D[k][j]
                    done = {(i, k), (k, j)}
                    yield names[i] + " to " + names[j] + " is shorter through " + node
