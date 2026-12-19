"""AC5 addendum - validate the delivered Figma source and read-only runtime evidence for order 2713.

This checker is separate from tools/check_all.py: the original 67 token/palette checks stay
untouched. It passes only when the repository holds the final Figma-saved .fig source and the
real evidence captured from it:

  design/figma/2713-dataviz-tokens.fig                    final Figma-saved .fig (ZIP container)
  design/figma/run/evidence-manifest.json                 schema v2 manifest (roles, bytes, sha256)
  design/figma/run/figma-runtime-verify.json              read-only Figma Plugin API readback
  design/figma/run/saved-fig-probe.json        read-only parse of the saved .fig
  docs/screenshots/figma-variables-modes.png              unedited Figma Variables panel capture
  docs/screenshots/figma-page06-overview-both-modes.png   unedited Figma page-06 overview capture

Independence: variable names/values, per-frame paint-binding histograms and text layers are
recomputed from design/figma/variables.figma.json, tokens/tokens.json and the two page-06 SVGs,
then compared with the saved .fig, the read-only runtime readback and the saved-.fig probe.
Offline model self-tests are not treated as runtime evidence; this checker validates the real artifacts.

Usage: python tools/check_figma_evidence.py
Optional live re-parse of the saved .fig: set OPENPENCIL_CLI_JS to the OpenPencil CLI's
bin/openpencil.js (and have node on PATH), or OPENPENCIL_BIN to an executable openpencil CLI.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checklib import CHECKS, ROOT, Report, flatten, load_tokens  # noqa: E402

SCHEMA_MANIFEST = "clawforge-2713-figma-evidence-manifest/v2"
SCHEMA_RUNTIME = "clawforge-2713-readonly-runtime-verify/v1"
SCHEMA_PROBE = "clawforge-2713-openpencil-saved-probe/v1"
PAGE_NAME = "06 图表与深色模式"
COLLECTION_NAME = "Brand color"
FRAME_NAMES = {"light": "06 图表与深色模式 · Light", "dark": "06 图表与深色模式 · Dark"}
FRAME_POS = {"light": (0, 0), "dark": (1380, 0)}
FRAME_SIZE = (1280, 1720)
FRAME_COUNTS = {"TEXT": 104, "RECTANGLE": 62, "ELLIPSE": 18, "VECTOR": 14}
BOUND_PER_FRAME = 258
DISTINCT_PER_FRAME = 48
PNG_SIZE = (2560, 1440)
SAMPLE_VARS = ("color/bg/page", "color/brand/6", "color/text/1", "color/chart/categorical/1")
EXPECTED_FIG_NAME = "clean-candidate-2713"
EXPECTED_EXPORTED_AT = "2026-12-19T14:52:35.945Z"
EXPECTED_RUNTIME_GENERATED_AT = "2026-12-19T14:59:40.423Z"

# Pinned identities of the captured originals. The manifest repeats them; both must agree with
# the actual bytes so a silently replaced artifact or edited manifest cannot pass.
PINNED = {
    "fig_source": {
        "path": "design/figma/2713-dataviz-tokens.fig", "bytes": 111446,
        "sha256": "428e9fb2d805d2a4441bfd5757ca4b9be923a7658fd6e9a4cdedb99f9708e03b",
    },
    "figma_runtime_verify": {
        "path": "design/figma/run/figma-runtime-verify.json", "bytes": 6110,
        "sha256": "3e48cb1d10796d4af86e0d1866f36b8618e97e872e6cd8298779b11857ebec4a",
    },
    "openpencil_saved_probe": {
        "path": "design/figma/run/saved-fig-probe.json", "bytes": 59934,
        "sha256": "df7bd695f7da3f26711e952f3e51e96aab7646751e829730fd9e4dcfa229d980",
    },
    "variable_panel_modes": {
        "path": "docs/screenshots/figma-variables-modes.png", "bytes": 290650,
        "sha256": "3580f3dec4ab12398e24bda528b67d62cb94ae81074dc172dedd7a3dd1abcdea",
    },
    "page06_overview_both_modes": {
        "path": "docs/screenshots/figma-page06-overview-both-modes.png", "bytes": 414206,
        "sha256": "6053a2e4f3ccb21f394d827d82d67989b6c01246226565ce242d793f26fcaf23",
    },
}
EVID = ROOT / "design" / "figma" / "run"
MANIFEST = EVID / "evidence-manifest.json"
RUNTIME = EVID / "figma-runtime-verify.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_iso(s: str) -> bool:
    try:
        datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return True
    except Exception:
        return False


def rgba_hex(v: dict) -> str:
    return "#" + "".join(f"{max(0, min(255, int(round(float(v[k]) * 255)))):02X}" for k in ("r", "g", "b"))


def rgba255(v: dict) -> tuple[int, int, int, float]:
    return tuple(int(round(float(v[k]) * 255)) for k in ("r", "g", "b")) + (float(v.get("a", 1)),)


def parse_svg(mode: str) -> list[dict]:
    root = ET.parse(ROOT / "design" / "figma" / f"page-06-chart-{mode}.svg").getroot()
    out = []
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag == "svg":
            continue
        out.append({"tag": tag, "attrs": dict(node.attrib), "text": (node.text or "").strip()})
    return out


def descriptor_data() -> tuple[dict, dict, dict]:
    doc = json.loads((ROOT / "design" / "figma" / "variables.figma.json").read_text(encoding="utf-8"))
    coll = doc["collections"][0]
    variables = {v["name"]: v for v in coll["variables"]}
    hexes = {"light": {}, "dark": {}}
    for name, v in variables.items():
        for mode in ("light", "dark"):
            hexes[mode][name] = rgba_hex(v["valuesByMode"][mode])
    return coll, variables, hexes


def expected_frames(coll: dict, variables: dict, hexes: dict, tokens: dict) -> dict:
    """Recompute per-frame expectations from SVGs + descriptor + tokens.json (not from evidence)."""
    flat = dict(flatten(tokens["color"], "color"))
    for name in variables:
        tkey = name.replace("/", ".")
        if tkey not in flat:
            raise SystemExit(f"descriptor variable not in tokens.json: {name}")
        for mode in ("light", "dark"):
            if hexes[mode][name] != flat[tkey]["$value"][mode].upper():
                raise SystemExit(f"descriptor/tokens disagreement: {name}.{mode}")

    pair_lookup: dict[tuple[str, str], list[str]] = {}
    for name in variables:
        pair_lookup.setdefault((hexes["light"][name], hexes["dark"][name]), []).append(name)

    def resolve(i: int, hx_light: str, hx_dark: str) -> str:
        cands = sorted(pair_lookup.get((hx_light.upper(), hx_dark.upper()), []))
        if not cands:
            raise SystemExit(f"no descriptor variable for element {i} pair {(hx_light, hx_dark)}")
        if len(cands) == 1:
            return cands[0]
        if 93 <= i <= 106:
            seq = [c for c in cands if c.startswith("color/chart/sequential/")]
            if len(seq) == 1:
                return seq[0]
        if 164 <= i <= 183:
            brand = [c for c in cands if c.startswith("color/brand/")]
            if len(brand) == 1:
                return brand[0]
        raise SystemExit(f"ambiguous descriptor variables for element {i}: {cands}")

    svgs = {m: parse_svg(m) for m in ("light", "dark")}
    if len(svgs["light"]) != 199 or len(svgs["dark"]) != 199:
        raise SystemExit("page-06 SVG element count changed")
    out = {}
    for mode in ("light", "dark"):
        other = "dark" if mode == "light" else "light"
        els, oels = svgs[mode], svgs[other]
        counts: dict[str, int] = {}
        bound: dict[str, int] = {}
        texts: list[str] = []

        def bump(d: dict, k: str) -> None:
            d[k] = d.get(k, 0) + 1

        def slot(i: int, field: str) -> str | None:
            a, oa = els[i]["attrs"], oels[i]["attrs"]
            h_this, h_other = a.get(field), oa.get(field)
            if not h_this or h_this == "none":
                return None
            return resolve(i, h_this if mode == "light" else h_other, h_other if mode == "light" else h_this)

        bg = slot(0, "fill")
        if bg is None:
            raise SystemExit("page background has no fill")
        # Frame background + the page-background SVG rectangle are both bound (2 slots).
        bump(bound, bg)
        for i in range(1, len(els)):
            tag = els[i]["tag"]
            type_name = {"text": "TEXT", "rect": "RECTANGLE", "circle": "ELLIPSE", "line": "VECTOR", "polyline": "VECTOR"}[tag]
            bump(counts, type_name)
            for field in ("fill", "stroke"):
                tok = slot(i, field)
                if tok:
                    bump(bound, tok)
            if tag == "text":
                texts.append(els[i]["text"])
        out[mode] = {"counts": counts, "bound": dict(sorted(bound.items())), "boundTotal": sum(bound.values()), "texts": texts}
    return out


def png_info(path: Path) -> dict:
    with Image.open(path) as im:
        fmt, mode, (w, h) = im.format, im.mode, im.size
        rgb = im.convert("RGB")
        raw = rgb.getcolors(maxcolors=w * h)
        counts = {c: n for n, c in raw} if raw is not None else {}
        gray = rgb.convert("L")
        stat = ImageStat.Stat(gray)
        mean_left = ImageStat.Stat(rgb.crop((0, 0, w // 2, h)).convert("L")).mean[0]
        mean_right = ImageStat.Stat(rgb.crop((w // 2, 0, w, h)).convert("L")).mean[0]
        left_counts = rgb.crop((0, 0, w // 2, h)).getcolors(maxcolors=(w // 2) * h)
        right_counts = rgb.crop((w // 2, 0, w, h)).getcolors(maxcolors=(w - w // 2) * h)
        left = {c: n for n, c in left_counts} if left_counts is not None else {}
        right = {c: n for n, c in right_counts} if right_counts is not None else {}
    return {"format": fmt, "mode": mode, "width": w, "height": h, "bytes": path.stat().st_size,
            "distinct": len(counts), "counts": counts, "stddev": stat.stddev[0],
            "mean": stat.mean[0], "mean_left": mean_left, "mean_right": mean_right,
            "left": left, "right": right}


def find_openpencil() -> list[str] | None:
    cli_js = os.environ.get("OPENPENCIL_CLI_JS")
    if cli_js and Path(cli_js).is_file():
        return [os.environ.get("NODE_BIN") or shutil.which("node") or "node", cli_js]
    binp = os.environ.get("OPENPENCIL_BIN") or shutil.which("openpencil")
    if binp and Path(binp).is_file() and Path(binp).suffix.lower() not in (".cmd", ".bat"):
        return [binp]
    return None


def main() -> int:
    rep = Report("ac5-figma-evidence")
    md: list[str] = [
        "# AC5 addendum - delivered Figma source and read-only runtime evidence (order 2713, rework 1)", "",
        "Generated by python tools/check_figma_evidence.py from the artifacts listed in",
        "design/figma/run/evidence-manifest.json (schema v2). Variable values, per-frame",
        "binding histograms and text layers are recomputed independently from",
        "design/figma/variables.figma.json, tokens/tokens.json and the two page-06 SVGs.", ""]

    def finish() -> int:
        code = rep.finish()
        md.extend(["", "## Checker lines", "", *["    " + line for line in rep.lines], ""])
        CHECKS.mkdir(parents=True, exist_ok=True)
        (CHECKS / "ac5-figma-evidence.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        return code

    artifacts_md: list[str] = []
    # ---------------- manifest + artifact hashes ----------------
    if not rep.check("manifest.exists", MANIFEST.is_file(), str(MANIFEST.relative_to(ROOT))):
        return finish()
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        rep.check("manifest.json", False, f"{type(exc).__name__}: {exc}")
        return finish()
    rep.check("manifest.schema", manifest.get("schema") == SCHEMA_MANIFEST, str(manifest.get("schema")))
    rep.check("manifest.order", manifest.get("order") == 2713 and manifest.get("rework") == 1, f"order={manifest.get('order')} rework={manifest.get('rework')}")
    rep.check("manifest.capturedAt", parse_iso(manifest.get("capturedAt", "")), str(manifest.get("capturedAt")))
    figma_meta = manifest.get("figma") or {}
    rep.check("manifest.figma_metadata", figma_meta.get("desktopVersion") == "126.12.8" and figma_meta.get("locale") == "zh-CN" and figma_meta.get("documentName") == EXPECTED_FIG_NAME, json.dumps(figma_meta, ensure_ascii=False))
    prov = manifest.get("provenance") or {}
    rep.check("manifest.provenance", all(isinstance(prov.get(k), str) and prov.get(k) for k in ("authoring", "finalization", "runtimeReadback", "savedFigProbe")), "authoring / finalization / runtimeReadback / savedFigProbe recorded")

    arts = manifest.get("artifacts") if isinstance(manifest.get("artifacts"), list) else []
    by_role: dict[str, dict] = {}
    dup_roles: list[str] = []
    for a in arts:
        if not isinstance(a, dict):
            continue
        role = a.get("role", "")
        if role in by_role:
            dup_roles.append(role)
        by_role[role] = a
    rep.check("manifest.roles_unique", not dup_roles, f"duplicates={dup_roles or 'none'}")
    unknown = sorted(set(by_role) - set(PINNED))
    rep.check("manifest.roles_known", not unknown and set(by_role) == set(PINNED), f"missing={sorted(set(PINNED) - set(by_role)) or 'none'}, unknown={unknown or 'none'}")
    for role, exp in PINNED.items():
        a = by_role.get(role) or {}
        declared_ok = a.get("path") == exp["path"] and a.get("bytes") == exp["bytes"] and str(a.get("sha256", "")).lower() == exp["sha256"]
        rep.check(f"artifact.{role}.declared", declared_ok, f"path={a.get('path')}, bytes={a.get('bytes')}, sha256={str(a.get('sha256', ''))[:16]}…")
        p = ROOT / exp["path"]
        exists = p.is_file()
        rep.check(f"artifact.{role}.exists", exists, exp["path"])
        if not exists:
            continue
        actual_bytes, actual_sha = p.stat().st_size, sha256(p)
        rep.check(f"artifact.{role}.bytes_pinned", actual_bytes == exp["bytes"], f"{actual_bytes} B (expected {exp['bytes']})")
        rep.check(f"artifact.{role}.sha256_pinned", actual_sha == exp["sha256"], f"{actual_sha[:16]}… (expected {exp['sha256'][:16]}…)")
        artifacts_md.append(f"| {role} | {exp['path']} | {actual_bytes} | {actual_sha} |")

    # ---------------- .fig container ----------------
    fig_path = ROOT / PINNED["fig_source"]["path"]
    fig_meta: dict = {}
    if rep.check("fig.exists", fig_path.is_file(), PINNED["fig_source"]["path"]):
        rep.check("fig.size", fig_path.stat().st_size == PINNED["fig_source"]["bytes"], f"{fig_path.stat().st_size} B")
        is_zip = zipfile.is_zipfile(fig_path)
        rep.check("fig.zip_container", is_zip, "Figma .fig ZIP container")
        if is_zip:
            with zipfile.ZipFile(fig_path) as zf:
                names = zf.namelist()
                rep.check("fig.members", all(n in names for n in ("canvas.fig", "thumbnail.png", "meta.json", "images/")), f"members={names}")
                rep.check("fig.crc", zf.testzip() is None, "CRC check over all members")
                try:
                    fig_meta = json.loads(zf.read("meta.json").decode("utf-8"))
                except Exception as exc:  # noqa: BLE001
                    rep.check("fig.meta.json", False, f"{type(exc).__name__}: {exc}")
                rep.check("fig.meta.file_name", fig_meta.get("file_name") == EXPECTED_FIG_NAME, repr(fig_meta.get("file_name")))
                rep.check("fig.meta.exported_at", fig_meta.get("exported_at") == EXPECTED_EXPORTED_AT and parse_iso(fig_meta.get("exported_at", "")), repr(fig_meta.get("exported_at")))
                rep.check("fig.thumbnail", "thumbnail.png" in names and zf.getinfo("thumbnail.png").file_size > 1000, f"thumbnail={zf.getinfo('thumbnail.png').file_size if 'thumbnail.png' in names else 0} B")
                canvas = zf.read("canvas.fig") if "canvas.fig" in names else b""
                rep.check("fig.canvas_kiwi", canvas[:8] == b"fig-kiwi" and len(canvas) > 50000, f"canvas.fig={len(canvas)} B, magic={canvas[:8]!r}")
        else:
            rep.check("fig.members", False, "not a ZIP container")

    # ---------------- independent expectations ----------------
    coll, variables, hexes = descriptor_data()
    tokens = load_tokens()
    expected = expected_frames(coll, variables, hexes, tokens)
    rep.check("independent.descriptor_tokens", len(variables) == 104 and all(hexes["light"][n] != "" for n in variables), "104 variables; descriptor values equal tokens.json for both modes")
    rep.check("independent.frame_histograms", expected["light"]["bound"] == expected["dark"]["bound"] and expected["light"]["boundTotal"] == BOUND_PER_FRAME == expected["dark"]["boundTotal"], f"light/dark histograms identical: {len(expected['light']['bound'])} distinct variables, {expected['light']['boundTotal']} paints each")
    rep.check("independent.text_layers", len(expected["light"]["texts"]) == 104 and len(expected["dark"]["texts"]) == 104 and expected["light"]["texts"] != expected["dark"]["texts"], "104 text layers per mode; light and dark texts differ")

    # ---------------- read-only Figma runtime readback ----------------
    runtime: dict | None = None
    if rep.check("runtime.exists", RUNTIME.is_file(), str(RUNTIME.relative_to(ROOT))):
        try:
            runtime = json.loads(RUNTIME.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            rep.check("runtime.json", False, f"{type(exc).__name__}: {exc}")
    runtime_mode_ids: dict[str, str] = {}
    if runtime is not None:
        r = runtime
        vrep = r.get("variableReport") or {}
        rcol = vrep.get("collection") or {}
        rep.check("runtime.schema", r.get("schema") == SCHEMA_RUNTIME, str(r.get("schema")))
        rep.check("runtime.generatedAt", r.get("generatedAt") == EXPECTED_RUNTIME_GENERATED_AT and parse_iso(r.get("generatedAt", "")), str(r.get("generatedAt")))
        rep.check("runtime.page_name", (r.get("page") or {}).get("name") == PAGE_NAME, repr((r.get("page") or {}).get("name")))
        top = (r.get("page") or {}).get("topLevel") or []
        rep.check("runtime.page_two_frames", [(n.get("name"), n.get("type")) for n in top] == [(FRAME_NAMES["light"], "FRAME"), (FRAME_NAMES["dark"], "FRAME")], f"topLevel={[(n.get('name'), n.get('type')) for n in top]}")
        rep.check("runtime.page_id", bool((r.get("page") or {}).get("id")), str((r.get("page") or {}).get("id")))
        rep.check("runtime.collection_name", rcol.get("name") == COLLECTION_NAME, repr(rcol.get("name")))
        modes = rcol.get("modes") or []
        mode_by_name = {m.get("name"): m.get("modeId") for m in modes}
        runtime_mode_ids = dict(mode_by_name)
        rep.check("runtime.modes", [m.get("name") for m in modes] == ["light", "dark"] and bool(mode_by_name.get("light")) and bool(mode_by_name.get("dark")) and mode_by_name["light"] != mode_by_name["dark"], f"modes={[(m.get('name'), m.get('modeId')) for m in modes]}")
        rep.check("runtime.default_mode_light", rcol.get("defaultModeId") == mode_by_name.get("light"), f"defaultModeId={rcol.get('defaultModeId')}")
        rep.check("runtime.collection_count", rcol.get("variableCount") == 104 and vrep.get("otherCollections") == [], f"variableCount={rcol.get('variableCount')}, otherCollections={vrep.get('otherCollections')}")
        rep.check("runtime.color_variables", vrep.get("colorVariables") == 104, f"colorVariables={vrep.get('colorVariables')}")
        rep.check("runtime.missing_mode_values", vrep.get("missingModeValue") == [], f"missingModeValue={vrep.get('missingModeValue')}")
        values = vrep.get("values") or {}
        rep.check("runtime.sample_value_keys", set(values) == set(SAMPLE_VARS), f"values keys={sorted(values)}")
        sample_bad: list[str] = []
        for name in SAMPLE_VARS:
            exp = variables[name]["valuesByMode"]
            for mode in ("light", "dark"):
                got = (values.get(name) or {}).get(mode)
                want = list(rgba255(exp[mode]))
                if not isinstance(got, list) or len(got) != 4:
                    sample_bad.append(f"{name}.{mode} missing")
                    continue
                if [int(got[0]), int(got[1]), int(got[2])] != want[:3] or abs(float(got[3]) - want[3]) > 0.001:
                    sample_bad.append(f"{name}.{mode} {got} != {want}")
        rep.check("runtime.sample_values_match_descriptor", not sample_bad, f"4 variables x 2 modes; mismatches={sample_bad[:4] or 'none'}")

        freps = r.get("frameReports") or []
        rep.check("runtime.frame_count", len(freps) == 2, f"frameReports={len(freps)}")
        rep.check("runtime.frame_ids_match_top", [f.get("id") for f in freps] == [n.get("id") for n in top], f"ids={[f.get('id') for f in freps]}")
        by_mode = {f.get("resolvedModeName"): f for f in freps}
        rep.check("runtime.frames_modes", set(by_mode) == {"light", "dark"} and len(by_mode) == 2, f"modes={sorted(by_mode)}")
        for mode in ("light", "dark"):
            f = by_mode.get(mode) or {}
            exp = expected[mode]
            mid = mode_by_name.get(mode)
            rep.check(f"runtime.frame.{mode}.name", f.get("name") == FRAME_NAMES[mode], repr(f.get("name")))
            rep.check(f"runtime.frame.{mode}.geometry", (f.get("width"), f.get("height")) == FRAME_SIZE, f"{f.get('width')}x{f.get('height')}")
            rep.check(f"runtime.frame.{mode}.explicit_mode", f.get("explicitModeId") == mid and f.get("explicitModeName") == mode and f.get("explicitModeId") == f.get("resolvedModeId"), f"explicit={f.get('explicitModeName')}/{f.get('explicitModeId')}, resolved={f.get('resolvedModeName')}/{f.get('resolvedModeId')}")
            rep.check(f"runtime.frame.{mode}.resolved_mode", f.get("resolvedModeId") == mid and f.get("resolvedModeName") == mode, f"resolved={f.get('resolvedModeName')}/{f.get('resolvedModeId')}")
            rep.check(f"runtime.frame.{mode}.node_count", f.get("nodeCount") == 199, f"nodes incl. frame={f.get('nodeCount')}")
            counts = {"TEXT": f.get("text"), "RECTANGLE": f.get("rect"), "ELLIPSE": f.get("ellipse"), "VECTOR": f.get("vector")}
            rep.check(f"runtime.frame.{mode}.element_counts", counts == FRAME_COUNTS == exp["counts"], f"actual={counts}")
            rep.check(f"runtime.frame.{mode}.bound_paints", f.get("boundPaints") == BOUND_PER_FRAME == exp["boundTotal"], f"boundPaints={f.get('boundPaints')} expected={exp['boundTotal']}")
            rep.check(f"runtime.frame.{mode}.unbound_solid", f.get("unboundSolidPaints") == 0, f"unboundSolidPaints={f.get('unboundSolidPaints')}")
            rep.check(f"runtime.frame.{mode}.distinct_bound", f.get("distinctBoundVariables") == DISTINCT_PER_FRAME == len(exp["bound"]), f"distinctBoundVariables={f.get('distinctBoundVariables')} expected={len(exp['bound'])}")
            used = f.get("usedVars") or {}
            rep.check(f"runtime.frame.{mode}.binding_histogram_exact", used == exp["bound"] and sum(used.values()) == BOUND_PER_FRAME, f"paints={sum(used.values())}, variables={len(used)}, equals independent recomputation")
            rep.check(f"runtime.frame.{mode}.no_unknown_variable", "UNKNOWN" not in used, "all bound variable ids resolve inside Brand color")
        rep.check("runtime.totals", sum(f.get("boundPaints", 0) for f in freps) == 516 and all(f.get("distinctBoundVariables") == 48 for f in freps), "516 bound paints over 2 frames; 48 distinct variables per frame")

    # ---------------- read-only OpenPencil parse of the saved .fig ----------------
    probe_path = ROOT / PINNED["openpencil_saved_probe"]["path"]
    probe: dict | None = None
    if rep.check("probe.exists", probe_path.is_file(), PINNED["openpencil_saved_probe"]["path"]):
        try:
            probe = json.loads(probe_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            rep.check("probe.json", False, f"{type(exc).__name__}: {exc}")
    if probe is not None:
        p = probe
        rep.check("probe.schema", p.get("schema") == SCHEMA_PROBE, str(p.get("schema")))
        ppage = p.get("page") or {}
        rep.check("probe.page_name", ppage.get("name") == PAGE_NAME, repr(ppage.get("name")))
        ppages = ppage.get("pages") or []
        rep.check("probe.only_page", len(ppages) == 1 and ppages[0].get("name") == PAGE_NAME and ppages[0].get("children") == 2, f"pages={[(x.get('name'), x.get('children')) for x in ppages]}")
        pcols = p.get("collections") or []
        rep.check("probe.one_collection", len(pcols) == 1 and pcols[0].get("name") == COLLECTION_NAME, f"collections={[c.get('name') for c in pcols]}")
        pcol = pcols[0] if pcols else {}
        pmodes = pcol.get("modes") or []
        pmode_by_name = {m.get("name"): m.get("modeId") for m in pmodes}
        rep.check("probe.modes", [m.get("name") for m in pmodes] == ["light", "dark"] and pcol.get("defaultModeId") == pmode_by_name.get("light"), f"modes={[(m.get('name'), m.get('modeId')) for m in pmodes]}, default={pcol.get('defaultModeId')}")
        rep.check("probe.mode_ids_match_runtime", not runtime_mode_ids or pmode_by_name == runtime_mode_ids, f"probe={pmode_by_name} runtime={runtime_mode_ids}")
        rep.check("probe.variable_count", p.get("colorVariables") == 104 and pcol.get("variableCount") == 104 and len(p.get("names") or []) == 104, f"colorVariables={p.get('colorVariables')}, collection.variableCount={pcol.get('variableCount')}")
        rep.check("probe.variable_names_exact", sorted(p.get("names") or []) == sorted(variables), f"missing={sorted(set(variables) - set(p.get('names') or []))[:3] or 'none'}, extra={sorted(set(p.get('names') or []) - set(variables))[:3] or 'none'}")
        pvals = p.get("valuesByMode") or {}
        bad_probe_raw: list[str] = []
        bad_probe_rgb: list[str] = []
        for name in variables:
            got = pvals.get(name)
            if not isinstance(got, dict) or set(got) != {"light", "dark"}:
                bad_probe_raw.append(f"{name} missing modes")
                continue
            for mode in ("light", "dark"):
                raw = got.get(mode)
                if not isinstance(raw, dict):
                    bad_probe_raw.append(f"{name}.{mode} missing")
                    continue
                expv = variables[name]["valuesByMode"][mode]
                for k in ("r", "g", "b"):
                    if abs(float(raw.get(k, 9)) - float(expv[k])) > 0.0006:
                        bad_probe_raw.append(f"{name}.{mode}.{k}")
                if abs(float(raw.get("a", 1)) - float(expv.get("a", 1))) > 0.0006:
                    bad_probe_raw.append(f"{name}.{mode}.a")
                if raw.get("rgb") != list(rgba255(expv)[:3]):
                    bad_probe_rgb.append(f"{name}.{mode}")
        rep.check("probe.values_count", len(pvals) == 104, f"variables with persisted mode values={len(pvals)}")
        rep.check("probe.values_rgba_persisted", not bad_probe_raw, f"208 values compared to variables.figma.json; mismatches={bad_probe_raw[:4] or 'none'}")
        rep.check("probe.values_rgb255_persisted", not bad_probe_rgb, f"208 RGB triples checked; mismatches={bad_probe_rgb[:4] or 'none'}")
        for name in SAMPLE_VARS:
            for mode in ("light", "dark"):
                expv = list(rgba255(variables[name]["valuesByMode"][mode]))
                got = (pvals.get(name) or {}).get(mode) or {}
                rep.check(f"probe.sample.{name.replace('/', '_')}.{mode}", (got.get("rgb") or []) + [got.get("a")] == expv, f"rgb={got.get('rgb')} a={got.get('a')}")
        pframes = p.get("frames") or []
        rep.check("probe.frame_count", len(pframes) == 2, f"frames={len(pframes)}")
        pcol_id = pcol.get("id")
        pby_mode: dict[str, dict] = {}
        for pf in pframes:
            rmap = pf.get("resolvedVariableModes") or {}
            emap = pf.get("explicitVariableModes") or {}
            rm = "dark" if rmap.get(pcol_id) == pmode_by_name.get("dark") else "light" if rmap.get(pcol_id) == pmode_by_name.get("light") else None
            if rm:
                pby_mode[rm] = pf
            rep.check("probe.frame_explicit_equals_resolved", bool(pcol_id) and emap.get(pcol_id) == rmap.get(pcol_id), f"{pf.get('name')}: explicit={emap.get(pcol_id)}, resolved={rmap.get(pcol_id)}")
        rep.check("probe.frames_modes", set(pby_mode) == {"light", "dark"} and len(pby_mode) == 2, f"modes={sorted(pby_mode)}")
        runtime_by_mode = {f.get("resolvedModeName"): f for f in ((runtime or {}).get("frameReports") or [])}
        for mode in ("light", "dark"):
            pf = pby_mode.get(mode) or {}
            exp = expected[mode]
            mid = pmode_by_name.get(mode)
            rep.check(f"probe.frame.{mode}.name", pf.get("name") == FRAME_NAMES[mode], repr(pf.get("name")))
            rep.check(f"probe.frame.{mode}.geometry", (pf.get("x"), pf.get("y"), pf.get("width"), pf.get("height")) == (FRAME_POS[mode][0], FRAME_POS[mode][1], FRAME_SIZE[0], FRAME_SIZE[1]), f"({pf.get('x')},{pf.get('y')}) {pf.get('width')}x{pf.get('height')}")
            rep.check(f"probe.frame.{mode}.explicit_resolved_mode", (pf.get("explicitVariableModes") or {}).get(pcol_id) == mid and (pf.get("resolvedVariableModes") or {}).get(pcol_id) == mid, f"expected modeId={mid}")
            rep.check(f"probe.frame.{mode}.node_count", pf.get("nodeCount") == 199 and pf.get("types") == {"FRAME": 1, **FRAME_COUNTS}, f"nodeCount={pf.get('nodeCount')}, types={pf.get('types')}")
            rep.check(f"probe.frame.{mode}.bound_paints", pf.get("boundPaints") == BOUND_PER_FRAME == exp["boundTotal"] and pf.get("unboundSolidPaints") == 0, f"bound={pf.get('boundPaints')}, unbound={pf.get('unboundSolidPaints')}")
            rep.check(f"probe.frame.{mode}.distinct_bound", pf.get("distinctBoundVariables") == DISTINCT_PER_FRAME == len(exp["bound"]), f"distinct={pf.get('distinctBoundVariables')}")
            used = pf.get("usedVars") or {}
            rep.check(f"probe.frame.{mode}.binding_histogram_exact", used == exp["bound"] and sum(used.values()) == BOUND_PER_FRAME and "UNKNOWN" not in used, f"paints={sum(used.values())}, variables={len(used)}, equals independent recomputation")
            texts = pf.get("texts") or []
            rep.check(f"probe.frame.{mode}.text_layers_exact", len(texts) == 104 and texts == exp["texts"], f"texts={len(texts)}, first={texts[0] if texts else None!r}")
            if mode in runtime_by_mode:
                rf = runtime_by_mode[mode]
                rep.check(f"probe.frame.{mode}.matches_runtime", pf.get("id") == rf.get("id") and pf.get("name") == rf.get("name") and pf.get("boundPaints") == rf.get("boundPaints") and used == (rf.get("usedVars") or {}), f"id={pf.get('id')} matches read-only Figma runtime report")
        rep.check("probe.frames_have_ids", all(bool(f.get("id")) for f in pframes) and len({f.get("id") for f in pframes}) == 2, f"ids={[f.get('id') for f in pframes]}")

    # optional live re-run of the read-only OpenPencil probe on the delivered .fig
    cli_cmd = find_openpencil()
    if cli_cmd is None:
        rep.note("SKIP openpencil.cli_rerun: OpenPencil CLI not configured (set OPENPENCIL_CLI_JS); persisted probe snapshot was validated above")
    elif probe is None:
        rep.check("openpencil.cli_rerun_matches_snapshot", False, "probe snapshot unavailable")
    else:
        script_path = ROOT / "tools" / "probe_saved_fig.js"
        try:
            proc = subprocess.run(cli_cmd + ["eval", str(fig_path), "--stdin", "--json"], input=script_path.read_bytes(), capture_output=True, timeout=240)
            if proc.returncode != 0:
                raise RuntimeError(f"exit={proc.returncode}: {proc.stderr.decode('utf-8', 'replace')[:300]}")
            live = json.loads(proc.stdout.decode("utf-8-sig"))
            rep.check("openpencil.cli_rerun_matches_snapshot", live == probe, f"live OpenPencil 0.18.0 eval of saved .fig equals {PINNED['openpencil_saved_probe']['path']}")
        except Exception as exc:  # noqa: BLE001
            rep.check("openpencil.cli_rerun_matches_snapshot", False, f"{type(exc).__name__}: {exc}")

    # ---------------- real PNG screenshots ----------------
    pngs: dict[str, dict] = {}
    for role in ("variable_panel_modes", "page06_overview_both_modes"):
        p = ROOT / PINNED[role]["path"]
        if not rep.check(f"png.{role}.exists", p.is_file(), PINNED[role]["path"]):
            continue
        try:
            info = png_info(p)
        except Exception as exc:  # noqa: BLE001
            rep.check(f"png.{role}.decodes", False, f"{type(exc).__name__}: {exc}")
            continue
        pngs[role] = info
        rep.check(f"png.{role}.format", info["format"] == "PNG" and info["mode"] == "RGB", f"format={info['format']}, mode={info['mode']}")
        rep.check(f"png.{role}.size_2560x1440", (info["width"], info["height"]) == PNG_SIZE, f"{info['width']}x{info['height']}")
        rep.check(f"png.{role}.not_blank", info["distinct"] >= 1000 and info["stddev"] >= 4.0, f"distinct={info['distinct']}, stddev={info['stddev']:.2f}, mean={info['mean']:.1f}")

    brand6 = variables["color/brand/6"]["valuesByMode"]
    bg_page = variables["color/bg/page"]["valuesByMode"]
    b6 = {"light": tuple(int(round(float(brand6["light"][k]) * 255)) for k in ("r", "g", "b")), "dark": tuple(int(round(float(brand6["dark"][k]) * 255)) for k in ("r", "g", "b"))}
    bg = {"light": tuple(int(round(float(bg_page["light"][k]) * 255)) for k in ("r", "g", "b")), "dark": tuple(int(round(float(bg_page["dark"][k]) * 255)) for k in ("r", "g", "b"))}
    if "variable_panel_modes" in pngs:
        info = pngs["variable_panel_modes"]
        rep.check("png.variable_panel_modes.brand6_light_pixels", info["counts"].get(b6["light"], 0) >= 200, f"RGB{b6['light']} pixels={info['counts'].get(b6['light'], 0)}")
        rep.check("png.variable_panel_modes.brand6_dark_pixels", info["counts"].get(b6["dark"], 0) >= 200, f"RGB{b6['dark']} pixels={info['counts'].get(b6['dark'], 0)}")
        rep.check("png.variable_panel_modes.two_mode_values_visible", b6["light"] != b6["dark"] and info["counts"].get(b6["light"], 0) >= 200 and info["counts"].get(b6["dark"], 0) >= 200, f"distinct swatch colours {b6['light']} and {b6['dark']} both present")
    if "page06_overview_both_modes" in pngs:
        info = pngs["page06_overview_both_modes"]
        rep.check("png.page06_overview.light_bg_pixels", info["counts"].get(bg["light"], 0) >= 50000 and info["left"].get(bg["light"], 0) >= 40000, f"light bg RGB{bg['light']}: total={info['counts'].get(bg['light'], 0)}, left={info['left'].get(bg['light'], 0)}")
        rep.check("png.page06_overview.dark_bg_pixels", info["counts"].get(bg["dark"], 0) >= 50000 and info["right"].get(bg["dark"], 0) >= 40000, f"dark bg RGB{bg['dark']}: total={info['counts'].get(bg['dark'], 0)}, right={info['right'].get(bg['dark'], 0)}")
        rep.check("png.page06_overview.brand6_both_modes_pixels", info["counts"].get(b6["light"], 0) >= 500 and info["counts"].get(b6["dark"], 0) >= 500, f"brand6 light RGB{b6['light']} px={info['counts'].get(b6['light'], 0)}, dark RGB{b6['dark']} px={info['counts'].get(b6['dark'], 0)}")
        rep.check("png.page06_overview.left_brighter_than_right", info["mean_left"] > info["mean_right"] + 20.0, f"left-half mean luma={info['mean_left']:.1f}, right-half={info['mean_right']:.1f}")

    # ---------------- readable report ----------------
    md += ["## Delivered Figma source and evidence artifacts", "",
           "| role | path | bytes | sha256 |", "| --- | --- | ---: | --- |", *artifacts_md, "",
           "## Figma-saved source (.fig)", "",
           f"- delivered file: {PINNED['fig_source']['path']} ({PINNED['fig_source']['bytes']} B, sha256 {PINNED['fig_source']['sha256']})",
           f"- container: ZIP with canvas.fig / thumbnail.png / meta.json / images/; meta file_name {fig_meta.get('file_name')}, exported_at {fig_meta.get('exported_at')}", ""]
    if runtime is not None:
        r = runtime
        vrep = r.get("variableReport") or {}
        rcol = vrep.get("collection") or {}
        top = (r.get("page") or {}).get("topLevel") or []
        md += ["## Read-only Figma runtime readback", "",
               f"- report: {PINNED['figma_runtime_verify']['path']} · {SCHEMA_RUNTIME} · generatedAt {r.get('generatedAt')}",
               f"- page: {PAGE_NAME}; top-level frames: {FRAME_NAMES['light']} ({top[0].get('id') if len(top) > 0 else ''}) and {FRAME_NAMES['dark']} ({top[1].get('id') if len(top) > 1 else ''})",
               f"- collection: {rcol.get('name')} (only one), modes {', '.join(m.get('name', '') for m in rcol.get('modes', []))} (default light), variableCount {rcol.get('variableCount')}, colorVariables {vrep.get('colorVariables')}, missingModeValue {vrep.get('missingModeValue')}",
               "- sampled runtime values: " + "; ".join(f"{n} light={((vrep.get('values') or {}).get(n) or {}).get('light')} dark={((vrep.get('values') or {}).get(n) or {}).get('dark')}" for n in SAMPLE_VARS),
               "- per frame: 1280x1720; explicit mode == resolved mode; nodes incl. frame 199 (TEXT 104, RECTANGLE 62, ELLIPSE 18, VECTOR 14); bound paints 258 each / 516 total; unbound solid paints 0; distinct bound variables 48 each", ""]
    if probe is not None:
        md += ["## Persisted values in the saved .fig (OpenPencil read-only parse)", "",
               f"- probe: {PINNED['openpencil_saved_probe']['path']} · {SCHEMA_PROBE} produced by openpencil eval --json on the delivered .fig",
               "- one page 06 图表与深色模式, 398 nodes, 2 frames, 104 variables in the single Brand color collection with modes light / dark; both mode values persisted for all 104 variables (208 values compared to variables.figma.json)",
               "- frame explicit/resolved modes, 258 bound paints, 48 distinct variables, 0 unbound solid paints and 104 exact text layers per frame match the independent SVG/descriptor recomputation", ""]
    md += ["## Reproduce", "",
           "    python tools/check_figma_evidence.py",
           "    # optional live re-parse with OpenPencil CLI 0.18.0:",
           "    # OPENPENCIL_CLI_JS=<...>/@open-pencil/cli/bin/openpencil.js python tools/check_figma_evidence.py", ""]
    return finish()


if __name__ == "__main__":
    raise SystemExit(main())
