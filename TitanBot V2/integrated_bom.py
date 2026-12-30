"""Complete O schedules at the same datum as installed geometry."""

from collections import Counter
from design import table
from registered_bom import FAB, groups, rows
import cadquery as cq

DEST = FAB / "integrated"


def issue():
    counts = groups(rolling=True)
    buy = rows("registered/buy.csv")
    make = [
        p
        for p in rows("registered/make.csv")
        if not p["id"].startswith(("N01-F", "N02-", "N03-", "N04-", "L07-"))
    ]
    mapping = {r["item"]: r["references"] for r in rows("registered/coverage.csv")}
    refs = {
        "Wheel pin": "O03",
        "Core": "O04",
        "Roller": "O05",
        "Blind bearing": "B74",
        "Outer bearing": "B74",
    }
    for item in counts:
        family = item[:-3]
        if family in refs:
            mapping[item] = refs[family]
        if family in ("Hub", "Rim"):
            mapping[item] = "O" + mapping[item][1:]
    mapping["Axle cup"] = "D063"
    mapping["Driver bond"] = "D021 B75"
    buy.append(
        dict(
            id="B75",
            item="Thermal adhesive for D021",
            quantity="1 kit",
            part_no="8349TFM-45ML",
            supplier="DigiKey",
            url="https://www.digikey.com/en/products/detail/mg-chemicals/8349TFM-45ML/25557549",
            evidence="MG Chemicals 8349TFM TDS v3.0, 22 Sep 2025",
            verification="Prototype coupons only. Confirm insulation, wet area, aged bond strength and deck temperature. Do not coat the sense links.",
            model_groups="Driver bond",
        )
    )
    for p in make:
        if p["id"] == "D021":
            p.update(
                material="MG Chemicals 8349TFM (B75)",
                route="Meter into removable mask. Fixture 1.00 mm gap. Verify joint area, isolation and thermal impedance on coupons.",
            )
        if p["id"] == "D059":
            p.update(
                quantity="as fitted",
                route="Use for measured installed spring length >=4.88. Depth 4.51 +/-0.02.",
            )
        if p["id"] == "D063":
            p.update(
                quantity="as fitted",
                route="Use from 4.76 to below 4.88. Depth 4.39 +/-0.02. Nominal CAD.",
            )
        if p["id"] == "D060":
            p.update(
                route="Swiss turn. Under-head 78.00 and M1.6 x 0.35-6g. Use with selected O cup and B71."
            )
    (bearing,) = rows("rolling/buy.csv")
    buy.append(
        dict(
            bearing,
            evidence="Manufacturer dimensions. Confirm class and thrust capability.",
            model_groups="|".join(k for k in counts if mapping[k] == "B74"),
        )
    )
    for p in rows("rolling/make.csv"):
        if not p["id"].startswith("O"):
            continue
        key = p["id"]
        title = {
            "O01": "Inner rim",
            "O02": "Outer rim",
            "O03": "Screw axle",
            "O04": "Bearing core",
            "O05": "Tread",
            "O06": "Alignment gauge",
            "O07": "Outer race press tool",
            "O08": "Extra short guide cup",
        }[key[:3]]
        shape = cq.importers.importStep(str(FAB / "rolling" / p["solid"])).val()
        b = shape.BoundingBox()
        make.append(
            dict(
                p,
                item=title + (" " + key[4:] if "-" in key else ""),
                route=p["process"],
                x_mm=round(b.xlen, 4),
                y_mm=round(b.ylen, 4),
                z_mm=round(b.zlen, 4),
                volume_mm3=round(shape.Volume(), 4),
            )
        )
    used = Counter()
    for item, n in counts.items():
        for part in mapping[item].split():
            used[part] += n
    for p in buy + make:
        if p["id"][:3] in ("O01", "O02", "O03", "O04", "O05", "B74"):
            assert used[p["id"]] == int(p["quantity"]), p
    for name, data in (("buy", buy), ("make", make)):
        fields = list(data[0])
        assert len({p["id"] for p in data}) == len(data)
        table(
            DEST / (name + ".csv"),
            fields,
            [[p.get(k, "") for k in fields] for p in data],
        )
    table(
        DEST / "coverage.csv",
        "item instances references".split(),
        [[k, v, mapping[k]] for k, v in sorted(counts.items())],
    )
    print(len(buy), len(make), sum(counts.values()), used["B74"])


if __name__ == "__main__":
    issue()
