"""Short socket links and matching drill datums for 4195. Dimensions in mm."""
import re

def edit(board,ref,fn):
    start=board.index(':'+ref+'"')
    end=board.index('\n)',start)
    return board[:start]+fn(board[start:end])+board[end:]

def probe(i):
    return ((84.25 if i<5 else 101.08),7.52-2.54*(i%5))

def deck(data):
    for i in range(10):
        x,y=probe(i)
        def patch(p):
            p=re.sub(r'\(at [^()]+\)',f'(at {180+x:.3f} {115-y:.3f})',p,count=1)
            return (p.replace('size 0.85 0.85)(drill 0.45','size 1.58 1.58)(drill 1.05',1)
                    .replace('0.00000 1.10000)(size 0.85 0.85)(drill 0.45','0.86 1.27)(size 0.65 0.65)(drill 0.3'))
        data=edit(data,f'QT{i}',patch)
        data=edit(data,f'NT{i}',lambda p:p.replace('(drill 0.55)','(drill 0.7)').replace('size 1.1 1.1','size 1.17 1.17'))
        data=data.replace(f'start {265+16*(i//5):.5f} {108+2.25*(i%5):.5f}',f'start {180+x:.3f} {115-y:.3f}')
    data=data.replace('264.25000 107.00000','263.00000 105.75000').replace('264.50000 106.75000','263.25000 105.50000').replace('295.50000 106.75000','294.25000 105.50000')
    data=data.replace('263.25000 105.50000)(end 294.25000 105.50000','263.25000 105.50000)(end 265.50000 105.50000)(width 1.15)(layer "B.Cu")(net 54))\n(segment(start 265.50000 105.50000)(end 266.75000 106.75000)(width 1.15)(layer "B.Cu")(net 54))\n(segment(start 266.75000 106.75000)(end 295.50000 106.75000').replace('294.25000 105.50000','295.50000 106.75000')
    data=data.replace('260.00000 111.50000)(end 269.50000 102.00000','260.00000 111.50000)(end 260.00000 109.50000)(width 0.85)(layer "In2.Cu")(net 16))\n(segment(start 260.00000 109.50000)(end 266.25000 103.25000)(width 0.85)(layer "In2.Cu")(net 16))\n(segment(start 266.25000 103.25000)(end 268.25000 103.25000)(width 0.85)(layer "In2.Cu")(net 16))\n(segment(start 268.25000 103.25000)(end 269.50000 102.00000')
    data=data.replace('263.75000 113.75000','262.90000 113.75000').replace('263.75000 119.00000','262.90000 118.15000')
    data=edit(data,'QT4',lambda p:p.replace('0.86 1.27','1.4 0'))
    data=edit(data,'QT7',lambda p:p.replace('0.86 1.27','-0.86 1.27'))
    def rail(x,y):
        return f'(end {x} {y})(width 1.15)(layer "B.Cu")(net 54))\n(segment(start {x} {y})'
    data=data.replace('(end 295.50000 106.75000)',rail(278,106.75)+rail(279.25,105.5)+rail(282.75,105.5)+rail(284,106.75)+'(end 295.50000 106.75000)')
    return data

def servo(board):
    # J3 power pair. Carry both poles back to the original feed at full width.
    board=board.replace('114.700 90.000','111.900 90.000')
    def patch(p):
        p=p.replace('5442248','2x TSW-101-07-G-S').replace('123.870 121.165','114.000 121.165')
        p=p.replace('-3.65 -3.75','-1.32 -3.02').replace('3.65 3.75','1.22 3.02')
        return p.replace('(drill 1.1)','(drill 1.05)')
    board=edit(board,'J3',patch)
    return board.rstrip()[:-1]+"""
(segment(start 113.950 122.915)(end 123.820 122.915)(width 2.55)(layer "F.Cu")(net 42))
(segment(start 113.950 119.415)(end 123.820 119.415)(width 2.55)(layer "F.Cu")(net 11))
(via(at 123.82 119.415)(size 1.5)(drill .8)(layers "F.Cu" "B.Cu")(net 11))
(gr_text "VS"(at 114 125.4)(layer "F.SilkS")(effects(font(size .8 .8)(thickness .13))))
(gr_text "G"(at 114 116.9)(layer "F.SilkS")(effects(font(size .8 .8)(thickness .13))))
)
"""

def adc():
    from boards import ROOT,DEST,put
    dest=DEST/'Paired'
    src=ROOT/'electronics/paired'
    board=(src/'Paired.kicad_pcb').read_text(encoding='utf8')
    stack=(DEST/'Monitor/Monitor.kicad_pcb').read_text(encoding='utf8').splitlines()[:3]
    board='\n'.join(stack+board.splitlines()[3:])
    board=board.replace('120.000 90.000)(end 152.000','118.500 89.000)(end 152.000')
    board=edit(board,'J1',lambda p:p.replace('drill 0.6','drill 1.05').replace('1.45 1.45','1.58 1.58'))
    for i in range(10):
        x,y=probe(i)
        def patch(p):
            # Ground feedthroughs stay local to each RC network.
            p=re.sub(r'\(at [^()]+\)',f'(at {x+36:.3f} {98-y:.3f})',p,count=1)
            p=p.replace('size 0.86 0.86)(drill 0.4','size 1.58 1.58)(drill 1.05',1)
            return p.replace('0.000 1.100)(size 0.86 0.86)(drill 0.4',f'0.94 1.27)(size 0.65 0.65)(drill 0.3')
        board=edit(board,f'J{i+2}',patch)
        for j in range(2):
            a=f'{121.08+16*(i//5):.3f} {91.08+2.24*(i%5)+1.1*j:.3f}'
            b=f'{x+36+.94*j:.3f} {98-y+1.27*j:.3f}'
            board=board.replace(f'start {a}',f'start {b}')
    board=re.sub(r'\(net (\d+) "([A-Z]\w*)"\)',r'(net \1 "/\2")',board).replace('net_name "GND"','net_name "/GND"')
    put(dest/'Paired.kicad_pcb',board)
    for ext in ('sch','pro'):
        n='Paired.kicad_'+ext
        put(dest/n,(src/n).read_text(encoding='utf8'))
