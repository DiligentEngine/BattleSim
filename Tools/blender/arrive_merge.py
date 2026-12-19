#!/usr/bin/env python3
"""arrive_merge.py <scratch.glb> <unit.glb>: copies the Arrive animation arrive.py exported (the
scratch glb) into the unit's own glb, matching its channels' nodes by name, and leaves everything
else in the unit's glb as it was (its other clips, meshes and skin, byte for byte). A unit's glb
that already has an Arrive has it replaced. Prints each clip's name and length, before and after.
"""
import json, struct, sys


def read(path):
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, path
    off, doc, binary = 12, None, b""
    while off < len(data):
        n, kind = struct.unpack_from("<II", data, off)
        chunk = data[off + 8:off + 8 + n]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
        elif kind == 0x004E4942:
            binary = chunk
        off += 8 + n
    return doc, bytearray(binary)


def write(path, doc, binary):
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    binary = bytes(binary) + b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(binary), 0x004E4942) + binary)


def clips(doc, binary):
    out = {}
    for a in doc.get("animations", []):
        end = 0.0
        for s in a["samplers"]:
            end = max(end, doc["accessors"][s["input"]]["max"][0])
        out[a["name"]] = (round(end, 4), len(a["channels"]))
    return out


def main(scratch, target):
    sdoc, sbin = read(scratch)
    tdoc, tbin = read(target)
    before = clips(tdoc, tbin)

    src = next(a for a in sdoc["animations"] if a["name"] == "Arrive")
    names = {i: n.get("name") for i, n in enumerate(sdoc["nodes"])}
    by_name = {}
    for i, n in enumerate(tdoc["nodes"]):
        by_name.setdefault(n.get("name"), i)

    # Drop an Arrive already there (its data stays in the buffer, unused; a re-run is rare).
    tdoc["animations"] = [a for a in tdoc.get("animations", []) if a["name"] != "Arrive"]

    copied = {}

    def copy_accessor(i):
        if i in copied:
            return copied[i]
        acc = dict(sdoc["accessors"][i])
        view = sdoc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0)
        chunk = sbin[start:start + view["byteLength"]]
        tbin.extend(b"\0" * (-len(tbin) % 4))
        nv = {"buffer": 0, "byteOffset": len(tbin), "byteLength": len(chunk)}
        tbin.extend(chunk)
        tdoc["bufferViews"].append(nv)
        acc["bufferView"] = len(tdoc["bufferViews"]) - 1
        tdoc["accessors"].append(acc)
        copied[i] = len(tdoc["accessors"]) - 1
        return copied[i]

    samplers, channels, missing = [], [], set()
    for ch in src["channels"]:
        name = names[ch["target"]["node"]]
        if name not in by_name:
            missing.add(name)
            continue
        s = src["samplers"][ch["sampler"]]
        samplers.append({"input": copy_accessor(s["input"]), "output": copy_accessor(s["output"]),
                         "interpolation": s.get("interpolation", "LINEAR")})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": by_name[name], "path": ch["target"]["path"]}})
    if missing:
        print("not in the unit's glb, left out:", sorted(missing))
    tdoc["animations"].append({"name": "Arrive", "samplers": samplers, "channels": channels})
    tdoc["buffers"][0]["byteLength"] = len(tbin) + (-len(tbin) % 4)
    write(target, tdoc, tbin)

    after = clips(*read(target))
    changed = [k for k in before if k != "Arrive" and before[k] != after.get(k)]
    print("before:", {k: v for k, v in before.items()})
    print("after: ", {k: v for k, v in after.items()})
    print("other clips unchanged" if not changed else "CHANGED: %s" % changed)
    return 1 if changed or "Arrive" not in after else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
