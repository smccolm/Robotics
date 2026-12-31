"""Issue the Compact O04 independently of the archived wheel revision."""
import cadquery as cq
from deck import FAB
from compact_roller import issue


def sheet():
    """Use actual STEP section loops for both views on the RFQ drawing."""
    part=cq.importers.importStep(str(FAB/"O04.step")).val()
    cut=cq.Workplane("YZ").add(part).section().val()
    assert len(cut.Wires())==2
    shapes=[]
    for wire in cut.Wires():
        vertices=wire.Vertices()
        arcs=[e for e in wire.Edges() if e.geomType()=="CIRCLE"]
        assert len(arcs)==2
        loop=[]
        for a,b in zip(vertices,vertices[1:]+vertices[:1]):
            loop.append((a.Z,-a.Y))
            for edge in arcs:
                if not all(edge.distance(v)<1e-6 for v in (a,b)):continue
                forward=(edge.startPoint()-a.Center()).Length<1e-6
                for j in range(1,24):
                    p=edge.positionAt((j if forward else 24-j)/24)
                    loop.append((p.z,-p.y))
        # Verify the path order before emitting the projected section.
        area=abs(sum(x*b-y*a for (x,y),(a,b) in zip(loop,loop[1:]+loop[:1])))/2
        assert abs(area-cq.Face.makeFromWires(wire).Area())<.0001
        coords=" ".join(f"{x:g},{y:g}" for x,y in loop)
        shapes.append(f'<polygon points="{coords}" vector-effect="non-scaling-stroke"/>')
    (FAB/"O04.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 1050" width="288mm" height="210mm">
<title>O04 · Compact V2 roller core · Resin print and finish dimensions</title>
<defs>
<style>
text{{font-family:Arial,sans-serif;fill:#173344;font-size:22px}}
.head{{font-size:34px;font-weight:bold}} .tag{{font-weight:bold;font-size:18px;letter-spacing:2px;fill:#006e72}}
.note{{font-size:19px}} .dim{{font-weight:bold;fill:#005a6e}}
.ext{{fill:none;stroke:#8297a3;stroke-width:1.3}}
.span{{fill:none;stroke:#005a6e;stroke-width:1.6;marker-start:url(#tip);marker-end:url(#tip)}}
</style>
<marker id="tip" markerWidth="8" markerHeight="7" refX="7" refY="3.5" orient="auto-start-reverse">
<path d="M0 0L7 3.5L0 7Z" fill="#005a6e"/></marker>
<clipPath id="window"><rect x="65" y="625" width="570" height="334"/></clipPath>
<g id="section" fill="#bbe0e6" stroke="#173344" stroke-width="2.3">{"".join(shapes)}</g>
</defs>
<rect width="1440" height="1050" fill="white"/>
<text class="head" x="54" y="60">O04  /  Roller core</text>
<text class="tag" x="1386" y="57" text-anchor="end">TITANBOT   ·   COMPACT V2     /     SLA     /     mm</text>
<path class="ext" d="M54 88H1386M54 478H1386M710 502V900M54 975H1386"/>
<use href="#section" transform="translate(720 302) scale(40)"/>
<path d="M75 302H1365" stroke="#69858e" stroke-dasharray="24 6 3 6" stroke-width="1.4"/>
<path class="ext" d="M168 173V116M1272 173V116M161 178H88M161 426H88M1279 202H1353M1279 402H1353M400 431V462M1040 431V462"/>
<g class="span"><path d="M168 130H1272"/><path d="M101 178V426"/><path d="M1340 202V402"/>
<path d="M400 450H1040"/><path d="M511 208V254"/><path d="M928 254V350"/></g>
<g stroke="white" stroke-width="5" paint-order="stroke" text-anchor="middle">
<text x="720" y="121">27.60</text><text x="720" y="455">16.00</text>
<text transform="translate(89 302) rotate(-90)">Ø6.20</text>
<text transform="translate(1371 302) rotate(-90)">Ø5.00</text>
<text x="468" y="238">1.15</text>
<text transform="translate(911 302) rotate(-90)">Ø2.40</text>
</g>
<text x="720" y="336" text-anchor="middle" class="note">THROUGH BORE</text>
<text class="note" x="720" y="423" text-anchor="middle">Axial section through opposing keyways</text>
<text class="tag" x="54" y="525">BEARING SEAT   /   4× DETAIL</text>
<g clip-path="url(#window)"><use href="#section" transform="translate(-1584 1132) scale(160)"/></g>
<path class="ext" d="M208 775V557M240 730V603M624 664V557"/>
<path class="span" d="M208 570H624"/><path class="span" d="M240 617H624"/>
<text class="dim" x="416" y="561" text-anchor="middle">Ø4.50  ×  2.60 deep</text>
<text class="dim" x="432" y="608" text-anchor="middle">Ø5.00  ×  2.40 deep</text>
<path d="M242 751L302 807H366" fill="none" stroke="#005a6e" stroke-width="2"/>
<circle cx="242" cy="751" r="4" fill="#005a6e"/>
<text x="380" y="813" class="note">Outer ring shoulder</text>
<text x="380" y="846" class="note">0.20 axial relief</text>
<text class="tag" x="761" y="525">ONE PIECE    /    TOUGH RESIN    /    QTY 36</text>
<text x="761" y="582" font-weight="bold">01   Print a single drainable core</text>
<text x="761" y="617">Ø2.40 through. Keep supports clear of both bores.</text>
<text x="761" y="649">Wash and post-cure before gauging the finished seats.</text>
<text x="761" y="700" font-weight="bold">02   Six silicone keys at 60° intervals</text>
<text x="761" y="735">16.00 × 1.50 slots, 0.75 deep. R0.25 at the floor.</text>
<text x="761" y="767">Wall at slots 1.15. Minimum wall at seats 0.60.</text>
<text x="761" y="818" font-weight="bold">03   Finish from each face</text>
<text x="761" y="853">Keep seats coaxial. Bearing shoulder radius 0.10 max.</text>
<text x="761" y="885">Gauge both seats after overmoulding the tread.</text>
<text x="54" y="1019" class="note">Nominal dimensions only. Qualify fit and tolerances with MR52ZZ samples before production. Use O04.step for geometry.</text>
</svg>
""",encoding="utf-8",newline="\n")


def main():
    issue()
    sheet()


if __name__=="__main__":main()
