# Review record and reproduction

[Projects](../README.md) · [Pinned sources](sources.md) · [Parts](parts.md) · [Videos](videos.md) · [Original handoff](../Robotics-Codex-Handoff.md)

**Review date** 29 December 2026. The original handoff is preserved as the baseline. The linked guides add evidence and distinguish observations, host tests and proposed work.

## Scope and provenance

| Record | What was checked | Boundary |
|---|---|---|
| [Sources](../catalog/sources.csv) | Git trees at all 16 register pins plus the organization profile and independent display example. All 18 default-branch heads matched. There were 2,624 tracked paths in total. | A tree inventory identifies available files. Detailed analysis was selective. Commit dates use UTC. |
| [File manifest](../catalog/files.csv) | 231 selected files including 136 mechanical files, four circuit-design files, 59 code or configuration files and 32 reference files. Each downloaded file matched its Git blob ID. | No APK, build cache, historical key bundle or full third-party mirror is included in this repository. Root license labels describe files found. Check the upstream terms for the intended use. |
| [Videos](../catalog/videos.csv) | All 59 entries were sampled visually from YouTube timeline frames, generally eight views spread over each upload. English automatic captions were available for 52. Selected moments were also viewed in normal playback for each of the 17 SparkBot V2 and 14 TitanBot lessons. | Review covered selected moments. The audio was not reviewed. Cue times are navigation aids, and some captions transcribe technical names incorrectly. The placeholder contains no assembly steps. |
| [Meshes](../catalog/meshes.csv) | Read all 81 binary STLs and measured coordinate spans and edge incidence. Inspected FreeCAD XML, base SVG and selected STEP surfaces. | No recomputation in FreeCAD, slicing, electrical testing or physical fit check. |
| [Maker club](https://sites.google.com/view/harmony-maker-club/) | Recovered [G4 body and switch sheets](sumobots.md#g4-tethered-sumobot), a [wireless lineage statement](https://sites.google.com/view/harmony-maker-club/robotics/sumobots) and [2019 control listing](vex.md#2019-shooter). | Web documents can change. The VEX normalized digest is recorded in the guide. |

The [organization profile](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md) and issue trackers capture intentions. The [SparkBot source link](https://github.com/TrueNorthMech/SparkBot) returned 404. The playlist and [creator channel](https://www.youtube.com/channel/UCzTOqLY72rWK03O7x0CckMw/videos) showed no V2 assembly or shield episode beyond the 17 design uploads. Older lessons help explain design changes. Their dimensions are not interchangeable by default.

## Repeat the checks

Use Python 3.10+ from the repository root. The scripts use the standard library. The index check and Markdown generator work without downloads.

```sh
python tools/verify.py
python tools/render.py
```

The fetcher reads [the file list](../catalog/files.csv) and writes only to `.research/files/<repository name>/`. It verifies the file contents using the Git object header and blob ID before writing. It refuses to replace a mismatched local file. Move any intentional edits to a separate working directory before fetching another revision. A normal clone of this repository does not fetch third-party files.

```sh
python tools/parts.py fetch all
python tools/parts.py verify all
python tools/verify.py --sources
```

The first command uses the network for missing files. The next two are offline. To restrict retrieval, use the repository name without its owner and optionally `--group models`, `--group electronics`, `--group code`, `--group reference` or `--group stl`. For example, the following retrieves only the geometry needed for the whole mesh report.

```sh
python tools/parts.py fetch all --group stl
python tools/parts.py measure
```

For the C++ tests alone, use a C++17 compiler on PATH. The Windows run used a Visual Studio 2019 x64 Developer Command Prompt and Python 3.12.7. The runner also recognizes `g++` and `clang++`. Read the upstream code and checks before executing them. Only run trusted revisions.

```sh
python tools/parts.py fetch Bluetooth-Sumobot --group code
python tools/parts.py fetch AIP1640_LED_Matrix --group code
python tools/verify.py --cpp
```

The [VEX comparison](vex.md#how-to-verify-the-match) is optional and reads the live public document. It requires the two VEX source files in the cache.

```sh
python tools/parts.py fetch Vex_2019_Shooter --group code
python tools/verify.py --club
```

## What passed on this review

Passing here means that the check reproduced the observed behavior. Some tests deliberately preserve evidence of failures in the historical implementation.

| Check | Result | What the test omits |
|---|---|---|
| Mesh scan | 67 files had every exact-coordinate edge used twice. 14 need inspection. [See each flagged part](parts.md). | Edge multiplicity does not detect all intersections, disconnected shells, winding issues or print failures. |
| TitanBot | 26 PartDesign bodies in the master, no saved external file in its XLink entries, 3 mm shim holes at 8 mm pitch and 16.4 mm bezel apertures at 26 mm pitch. | The STEP tests target entity numbers at the pinned revision only. The scan does not resolve tolerances. |
| Bluetooth shield | Netlist and layout agree on U1.15 for D5 and the position of the D4 resistor junction. | Continuity, module levels and fabricated revision. |
| [Arduino bench](../checks/bench.cpp) | Compiled the pinned sketch and LED driver using local stubs. Reproduced persistent drive state, fragmented and combined command failures, PWM floor 5, 128 display addresses, clipping, transparent pattern zeros and brightness bytes. | The fake serial queue presents a fixed burst. Delays are no-ops. GPIO is recorded in memory. The display decoder samples rising clock edges, least significant bit first. No AVR timing or radio transport. |
| [Claver](claver.md) | Selected original methods loaded from Python syntax trees. The wrapped event reached zero system handlers, its inner object reached one. | Mock queue and socket, immediate GUI callback, no database, credentials, GTK rendering or device acknowledgement. |
| [VEX](vex.md) | Unpacked the tar member in memory and compared both source variants with the club listing. The packaged program matched after whitespace removal. | No toolchain build or evidence of what was flashed. |

The [measurement code](../tools/parts.py) reads stored binary STL floats without welding vertices. It computes maximum minus minimum on each axis and rounds to three decimals for reporting. A triangle contributes three undirected edges keyed by exact endpoint coordinates. The two counters record edges occurring once and more than twice. The flags split across Bluetooth Sumobot (3), G4 (1), Tethered (2), Pipe Layer (2) and Shooter (6). All 24 TitanBot exports passed this particular check.

## Updating this record

1. Keep the handoff unchanged. Compare new upstream heads with [the pinned revisions](../catalog/sources.csv), including both Claver deployment branches. Record changed evidence and the review date.
2. For a changed repository, review `git ls-tree -r <commit>`. Update its source row and the affected paths and blob IDs together. Revisit line links, named entities, licenses, tests and the expected counts in `tools/verify.py` before accepting a changed result.
3. Use a clean cache for a new snapshot. Recompute measurements with `tools/parts.py measure` and review differences in dimensions and edge flags. Preserve previous results through Git history.
4. Add video IDs and time cues to [videos.csv](../catalog/videos.csv). Keep the date and coverage method with each review. Use the topic and watch ID to resolve duplicate or stale episode numbers.
5. Regenerate the source, parts and video pages with `python tools/render.py`. Rerun the checks above. Record actual hardware revision, fixture, intended behavior and observation separately when hardware is available.
