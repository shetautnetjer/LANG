"""Independent fixture encoder for full and parent-bound component inventories."""
import hashlib


def digest(text):
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def witness(*items):
    return digest("".join(f"{len(x)}#{x}" for x in items))


def records(scope, graph, before=None, parent=None):
    result = {"@scope": digest("ptah36 " + scope)}
    if before is not None:
        result["@parent"] = digest(f"ptah37 {scope} {parent} {len(graph)}")
        for key in before.keys() - graph.keys():
            result[key] = digest("-")
    for key, (value, reads) in graph.items():
        if before is None or before.get(key) != graph[key]:
            result[key] = digest(" ".join([scope, key, value, "1", "1", *sorted(reads)]))
    return result


def coverage(epoch, members):
    anchor = witness("ptah-15/coverage/v1", str(epoch),
                     *(x for pair in sorted(members.items()) for x in pair))
    return witness("ptah-16/v1", anchor, "2", "capture", "reference", "format", "1")


def block(members):
    return str(len(members)) + "\n" + "".join(
        f"{k} {v}\n" for k, v in sorted(members.items()))
