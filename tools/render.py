"""Rebuild GitHub navigation from the checked-in CSVs, without network access."""
import re
from pathlib import Path
from urllib.parse import quote

from parts import FILES, ROOT, SOURCES, table

DOC = ROOT / "docs"
VIDEOS = {r["id"]: r for r in table("videos.csv")}


def save(name, lines):
    (DOC / name).write_text("\n".join(lines).strip() + "\n", encoding="utf8", newline="\n")


def link(row, display=None):
    repo, path = row["repository"], row["path"]
    rev = SOURCES[repo]["commit"]
    return f"[{display or Path(path).name}](https://github.com/{repo}/blob/{rev}/{quote(path)})"


def clock(seconds):
    mins, secs = divmod(int(seconds), 60)
    return f"{mins}:{secs:02d}"


def lessons():
    lines = ["# Video field notes", "",
             "[Projects](../README.md) · [CAD index](parts.md) · [All timestamps as CSV](../catalog/videos.csv)", "",
             "Each link opens a useful moment in the original upload. Times are minutes and seconds. "
             "The notes combine design observations with suggested fit checks. Numbers follow the playlist or, for older material, this index. "
             "A reference time points to a topic, sometimes the start of a sequence.", "",
             "Review on 29 December 2026 used sampled YouTube timeline frames and descriptions for 59 uploads, "
             "plus English auto captions where available (52). This includes one placeholder. "
             "For SparkBot V2 and TitanBot, the second link in each row opens a moment also inspected during playback in the YouTube player. "
             "Review was selective, with no full-length audio pass. Confirm dimensions in CAD or on hardware.", "",
             "[SparkBot V2](#sparkbot-v2) · [TitanBot](#titanbot) · [Earlier FreeCAD lessons](#earlier-freecad-lessons) · "
             "[G4](#g4) · [Demonstrations](#demonstrations)", ""]
    for prefix, title, context in [
        ("S", "SparkBot V2", "[Design dependencies](sparkbot.md) · [Playlist](https://www.youtube.com/playlist?list=PL657lv-UAYJ4uOb9haX3jw7yf74bmhVXi)"),
        ("T", "TitanBot", "[Engineering notes](titanbot.md) · [Paired exports](parts.md#titanbot) · [Playlist](https://www.youtube.com/playlist?list=PL657lv-UAYJ7tOfOpE_gaSxdD-4ZY3b3T)"),
        ("E", "Earlier FreeCAD lessons", "Predecessor designs grouped by topic. Treat mounting patterns as revision-specific."),
        ("G", "G4", "[Body, controller and two dimension sheets](sumobots.md#g4-tethered-sumobot). G08–G10 are the three long controller uploads. G11 has a duplicate episode number."),
        ("D", "Demonstrations", "Frames establish visible activity only. D03 and D04 have very low resolution.")]:
        lines += [f"## {title}", "", context, "", "| ID | Topic | Cue | Length | Observation and use |", "|---|---|---|---:|---|"]
        for key, v in VIDEOS.items():
            if key.startswith(prefix):
                t = clock(v["reference_second"])
                cue = f"[{t}]({v['url']})"
                if sec := v["playback_second"]:
                    cue += f" · [{clock(sec)}]({v['url'].split('&')[0]}&t={sec}s)"
                lines.append(f"| {key} | {v['topic']} | {cue} | {clock(v['seconds'])} | {v['note']} |")
        lines.append("")
    save("videos.md", lines)


def library():
    lines = ["# Source and software index", "",
             "[Projects](../README.md) · [Models](parts.md) · [Full revisions](../catalog/sources.csv) · [File IDs](../catalog/files.csv)", "",
             "The 16 project repositories and two context sources matched the handoff pins on 29 December 2026. "
             "The dates are default-branch commit dates in UTC. Counts are paths in the full Git trees. "
             "The local retrieval list is selective. License labels report root files only. Check upstream terms before reuse.", "",
             "| Project or source | Commit | Date | Paths | Root license file |", "|---|---|---|---:|---|"]
    for repo, source in SOURCES.items():
        license_row = next((f for f in FILES if f["repository"] == repo and f["path"] == "LICENSE"), None)
        label = link(license_row, source["root_license"]) if license_row else "None found"
        lines.append(f"| [{repo}](https://github.com/{repo}) | [{source['commit'][:12]}]({source['tree']}) | "
                     f"{source['commit_utc']} | {source['tracked_files']} | {label} |")
    lines += ["", "## Selected code, electronics and reading", "",
              "Open a file at the pinned commit. The selections are useful for analysis and do not contain complete development environments.", ""]
    for repo in SOURCES:
        rows = [r for r in FILES if r["repository"] == repo and r["group"] != "models" and r["path"] != "LICENSE"]
        lines += ["### " + repo.split("/")[1], ""]
        for group in ["reference", "electronics", "code"]:
            items = [link(r) for r in rows if r["group"] == group]
            if items:
                lines += [f"**{group.title()}**  " + " · ".join(items), ""]
    save("sources.md", lines)


def episode(r):
    return int(re.search(r"Ep (\d+)", r["path"])[1])


def model_index():
    lines = ["# Mechanical library", "",
             "[Projects](../README.md) · [Video notes](videos.md) · [Measurements CSV](../catalog/meshes.csv) · [Method](review.md)", "",
             "Open the model or mesh at its reviewed commit. Spans are maximum minus minimum along the stored X, Y and Z axes, "
             "in **file units**. STL carries no unit field. The values describe the mesh in its exported orientation. "
             "Check the intended scale and mating surfaces in the native design.", "",
             "The last column counts edges used by exactly one triangle and by more than two triangles, respectively. "
             "A dash means both counts are zero. Inspect flagged files for open surfaces or coincident geometry. "
             "This test alone cannot certify a solid.", "",
             "[TitanBot](#titanbot) · [Bluetooth](#bluetooth-sumobot) · [G4](#g4-tethered-sumobot) · "
             "[Tethered](#tethered-sumobot) · [Shooter](#vex-shooter) · [Pipe Layer](#vex-pipe-layer)", ""]
    for project, title in [("TitanBot", "TitanBot"), ("Bluetooth-Sumobot", "Bluetooth Sumobot"),
                           ("G4-Tethered-Sumobot", "G4 Tethered Sumobot"), ("Tethered-Sumobot", "Tethered Sumobot"),
                           ("Vex_2019_Shooter", "VEX Shooter"), ("Vex_2018_PipeLayer", "VEX Pipe Layer")]:
        rows = [r for r in FILES if r["repository"].endswith("/" + project) and r["group"] == "models"]
        parts = [r for r in table("meshes.csv") if r["repository"].endswith("/" + project)]
        lines += [f"## {title}", ""]
        if project == "TitanBot":
            extra = [link(r) for r in rows if "Master Assembly" in r["path"] or r["path"].endswith(".svg")]
            lines += [" · ".join(extra), "", "| Lesson | FreeCAD | STEP exports |", "|---|---|---|"]
            for n in range(1, 15):
                group = [r for r in rows if f"Ep {n} -" in r["path"]]
                model, = [r for r in group if r["path"].endswith(".FCStd")]
                steps = [r for r in group if r["path"].endswith(".step")]
                items = " · ".join(link(r, Path(r["path"]).stem.split("TitanBot - ")[1]) for r in steps)
                v = VIDEOS[f"T{n:02}"]
                lines.append(f"| [{n:02}]({v['url']}) | {link(model, v['topic'])} | {items} |")
            lines.append("")
            parts.sort(key=episode)
        else:
            native = [link(r) for r in rows if r["path"].endswith(".blend")]
            if native:
                lines += ["**Blender**  " + " · ".join(native), ""]
        lines += ["| STL | X × Y × Z | Triangles | Edges 1 / 3+ |", "|---|---:|---:|---:|"]
        for m in parts:
            a, b = m["edges_once"], m["edges_over_twice"]
            counts = "—" if a == b == "0" else f"**{a} / {b}**"
            name = Path(m["path"]).stem.replace(" - TitanBot - ", " · ")
            spans = " × ".join(f"{float(m[k]):g}" for k in "xyz")
            lines.append(f"| {link(m, name)} | {spans} | {int(m['triangles']):,} | {counts} |")
        lines.append("")
    save("parts.md", lines)


if __name__ == "__main__":
    lessons()
    library()
    model_index()
