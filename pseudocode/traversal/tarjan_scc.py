def run(graph, start):
    number = {}      # the order in which nodes are entered
    low = {}         # the lowest number on the stack that a node can reach
    stack = []
    components = []
    for start in graph.nodes:
        if start not in number:
            yield from walk(graph, start, number, low, stack, components)


def walk(graph, node, number, low, stack, components):
    number[node] = low[node] = len(number)
    stack.append(node)
    done = set(number) - set(stack)
    dist = labels(number, low)
    yield "enter " + str(node)
    for edge in graph.Out(node):
        after = edge.dst
        if after not in number:
            yield from walk(graph, after, number, low, stack, components)
            low[node] = min(low[node], low[after])
        elif after in stack:
            low[node] = min(low[node], number[after])
        else:
            continue
        done = set(number) - set(stack)
        dist = labels(number, low)
        yield str(node) + " can reach number " + str(low[node])
    if low[node] == number[node]:
        # Nothing above it can be reached, so the component ends here.
        first = stack.index(node)
        components.append(stack[first:])
        del stack[first:]
        done = set(number) - set(stack)
        yield "component: " + ", ".join(map(str, components[-1]))


def labels(number, low):
    # Shown under each node.
    return {node: str(number[node]) + " / " + str(low[node]) for node in number}
