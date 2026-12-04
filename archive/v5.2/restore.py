#!/usr/bin/env python3
"""Reconstruct the archived graph without external services or dependencies."""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent
def require(ok, msg):
    if not ok: raise ValueError(msg)
def sha(data): return hashlib.sha256(data).hexdigest()
def unpack(data, expected):
    out = bytearray()
    i = 0
    while i < len(data):
        tag = data[i]; i += 1
        if tag < 128:
            n = tag + 1
            require(i+n <= len(data), "truncated literals")
            out.extend(data[i:i+n]); i += n
        else:
            require(i+2 <= len(data), "truncated match")
            d = int.from_bytes(data[i:i+2], "big"); i += 2
            require(0 < d <= len(out), "invalid offset")
            for _ in range(tag-128+3): out.append(out[-d])
        require(len(out) <= expected, "oversized segment")
    require(len(out) == expected, "segment size")
    return bytes(out)
def main():
    m = json.loads((ROOT/"manifest.json").read_text(encoding="utf-8"))
    parts = []
    for p in m["segments"]:
        packed = (ROOT/p["file"]).read_bytes()
        require(len(packed)==p["packedBytes"] and sha(packed)==p["packedSHA256"], "packed SHA256 mismatch: "+p["file"])
        raw = unpack(packed,p["bytes"])
        require(sha(raw)==p["sha256"], "raw SHA256 mismatch: "+p["file"])
        parts.append(raw)
    graph = b"".join(parts)
    require(len(graph)==m["bytes"] and sha(graph)==m["sha256"], "graph integrity")
    data=json.loads(graph)
    for k,n in m["expected"].items(): require(len(data[k])==n, "count: "+k)
    ids={e["id"] for e in data["entities"]}
    require(len(ids)==len(data["entities"]), "duplicate entity IDs")
    require(all(r["from"] in ids and r["to"] in ids for r in data["relations"]), "dangling relation")
    target=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ROOT/"graph.json")
    require(not target.exists() or target.read_bytes()==graph, "refusing to overwrite different file")
    target.write_bytes(graph)
    print(json.dumps({"status":"PASS","sha256":sha(graph),"bytes":len(graph),"counts":m["expected"]}))
if __name__=="__main__": main()
