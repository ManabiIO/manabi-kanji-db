"""Read Japanese glyph geometry from the pinned KanjiVG archive.

The research edition retains its own evidence revision. Runtime groups preserve
stroke order and use exact scalar and XML group identities across revisions.
"""
from __future__ import annotations

import hashlib
import re
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

KANJIVG_REVISION = "70a0b7ae0c18ceb5cb358274b029cce0234a43bc"
KANJIVG_SHA256 = "6131533e905365c1c0b0aa763eb24c53483e12874e15b654c94f07b7bfd36365"
SVG = "{http://www.w3.org/2000/svg}"
KVG_NAMESPACES = {
    "http://kanjivg.tagaini.net",
    "http://kanjivg.tagaini.net/",
    "https://kanjivg.tagaini.net/",
}
PATH_DATA = re.compile(r"[MmLlHhVvCcSsQqTtZzEe0-9.,+\-\s]+")


def kanjivg_attributes(group: ET.Element) -> dict[str, str]:
    result = {}
    for key, value in group.attrib.items():
        namespace, delimiter, local = key.partition("}")
        if delimiter and namespace[1:] in KVG_NAMESPACES:
            if local in result:
                raise ValueError(f"ambiguous KanjiVG attribute: {local}")
            result[local] = value
    return result


def read_geometry(literal: str, data: bytes) -> dict:
    if len(data) > 200_000 or b"<!ENTITY" in data:
        raise ValueError(f"invalid SVG for {literal}")
    start = re.search(rb"<svg\s", data)
    if start is None:
        raise ValueError(f"missing SVG for {literal}")
    root = ET.fromstring(data[start.start():])
    if root.tag != SVG + "svg" or root.get("viewBox") != "0 0 109 109":
        raise ValueError(f"unsupported viewport for {literal}")
    group_id = f"kvg:{ord(literal):05x}"
    group = next((g for g in root.iter(SVG + "g") if g.get("id") == group_id), None)
    if group is None or kanjivg_attributes(group).get("element") != literal:
        raise ValueError(f"wrong KanjiVG root for {literal}")
    paths = list(group.iter(SVG + "path"))
    if not 1 <= len(paths) <= 64:
        raise ValueError(f"invalid stroke count for {literal}")
    strokes, indices = [], {}
    for index, path in enumerate(paths):
        identifier, drawing = path.get("id"), path.get("d", "")
        if not identifier or identifier in indices or len(drawing) > 8000 or not PATH_DATA.fullmatch(drawing):
            raise ValueError(f"invalid stroke in {literal}")
        strokes.append({"id": identifier, "path": drawing})
        indices[identifier] = index

    groups, selected = [], []
    identifiers = set()

    def visit(node, parent, inside_selected):
        identifier = node.get("id")
        if not identifier or identifier in identifiers:
            raise ValueError(f"invalid group in {literal}")
        identifiers.add(identifier)
        attrs = kanjivg_attributes(node)
        row = {
            "id": identifier, "parent": parent, "attributes": attrs,
            "strokes": [indices[path.attrib["id"]] for path in node.iter(SVG + "path")],
        }
        groups.append(row)
        if parent is not None and not inside_selected and attrs.get("element"):
            selected.append(row)
            inside_selected = True
        for child in node.findall(SVG + "g"):
            visit(child, identifier, inside_selected)

    visit(group, None, False)
    components, used = [], set()
    for row in selected:
        if row["id"] in used:
            continue
        attrs = row["attributes"]
        binding = [row]
        if attrs.get("part"):
            parts = [
                other for other in selected
                if other["parent"] == row["parent"] and other["attributes"].get("part")
                and other["attributes"].get("number") == attrs.get("number")
                and other["attributes"].get("element") == attrs["element"]
            ]
            if len({part["attributes"]["part"] for part in parts}) == len(parts):
                binding = parts
        ids = [item["id"] for item in binding]
        used.update(ids)
        components.append({
            "id": ids[0], "groups": ids, "shape": attrs["element"], "roles": ["Part"],
            "strokes": sorted({s for part in binding for s in part["strokes"]}),
            "related": [], "visibleRelated": [],
        })
    return {"character": literal, "groups": groups, "strokes": strokes,
            "components": components, "sourceSHA256": hashlib.sha256(data).hexdigest(),
            "sourceURLs": [f"https://github.com/KanjiVG/kanjivg/blob/{KANJIVG_REVISION}/kanji/{ord(literal):05x}.svg"]}


# KanjiVG has no base files for these exact scalars. The component arrangements
# follow the Japanese IDS entries. These are attributed local adaptations.
ADAPTED_DRAWINGS = {
    "你": ("⿰亻尔", 7, "d276971d2b289b474f713f43a928b8e01cd8e236aa660ffac3a7ba340714e814"),
    "吧": ("⿰口巴", 7, "57fd6c8fb8a7c4e90124ef8452c28c4f3e80686389292dab4e3c7e9ad8166c92"),
    "﨑": ("⿰山竒", 12, "c741b5cd5906812e396135a4e143dc71544025b030ce6997c414a07749c9c47f"),
}
ADAPTED_URL = "https://github.com/ManabiIO/manabi-kanji-db/blob/main/sources/kanjivg-priority-variants"


def adapted_geometry(root: Path, literal: str) -> dict:
    ids, count, digest = ADAPTED_DRAWINGS[literal]
    name = f"{ord(literal):05x}.svg"
    path = root / "sources" / "kanjivg-priority-variants" / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 200_000:
        raise ValueError(f"missing or invalid adapted drawing for {literal}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"adapted drawing digest mismatch for {literal}")
    record = read_geometry(literal, data)
    record["sourceURLs"] = [f"{ADAPTED_URL}/{name}"]
    components = record["components"]
    if (len(record["strokes"]) != count or "".join(p["shape"] for p in components) != ids[1:]
            or [i for p in components for i in p["strokes"]] != list(range(count))):
        raise ValueError(f"adapted drawing does not match component or stroke inventory for {literal}")
    return record


def verified_drawings(path: Path, literals: set[str]):
    """Iterate exact base SVGs from the bytes whose digest was verified."""
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != KANJIVG_SHA256:
            raise ValueError("unexpected KanjiVG archive digest")
        source.seek(0)
        prefix = f"kanjivg-{KANJIVG_REVISION}/kanji/"
        seen = set()
        with tarfile.open(fileobj=source, mode="r|gz") as archive:
            for entry in archive:
                if not entry.name.startswith(prefix):
                    continue
                filename = entry.name[len(prefix):]
                if not re.fullmatch(r"[0-9a-f]{5,6}\.svg", filename):
                    continue
                literal = chr(int(filename[:-4], 16))
                if literal not in literals:
                    continue
                if literal in seen or not entry.isfile() or entry.size > 200_000:
                    raise ValueError(f"invalid KanjiVG member: {entry.name}")
                seen.add(literal)
                yield literal, archive.extractfile(entry).read()
