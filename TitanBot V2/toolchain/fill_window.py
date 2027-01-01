"""Copy only copper plane fills from the pinned KiCad image to the source layout."""

from pathlib import Path
import re
import tempfile
import sys
import pcbnew

file = Path(sys.argv[1] if len(sys.argv) > 1 else "electronics/window/Window.kicad_pcb")
pcb = pcbnew.LoadBoard(str(file))
pcbnew.ZONE_FILLER(pcb).Fill(pcb.Zones())


def zones(doc):
    for m in re.finditer(r"\(zone(?=[(\s])", doc):
        level = 0
        for i in range(m.start(), len(doc)):
            level += (doc[i] == "(") - (doc[i] == ")")
            if level == 0:
                raw = doc[m.start() : i + 1]
                layer = re.search(r'\(layer\s+"([^"]+)"', raw)[1]
                net = re.search(r'\(net_name\s*"([^"]+)"', raw)[1]
                yield (layer,net), raw
                break


with tempfile.TemporaryDirectory() as d:
    temp = Path(d) / "Window.kicad_pcb"
    pcbnew.SaveBoard(str(temp), pcb)
    updated = dict(zones(temp.read_text()))
    doc = file.read_text()
    assert len(updated) == (5 if file.name in ("AGS.kicad_pcb","AGL.kicad_pcb") else 3 if file.name=="Deck.kicad_pcb" else 1 if file.name=="Paired.kicad_pcb" else 2)
    for layer, raw in zones(doc):
        item = updated[layer]
        original = (
            raw.split("(filled_polygon")[0].rstrip()
            if "(filled_polygon" in raw
            else raw[:-1]
        )
        doc = doc.replace(raw, original + "\n" + item[item.index("(filled_polygon") :])
    file.write_text(doc)
