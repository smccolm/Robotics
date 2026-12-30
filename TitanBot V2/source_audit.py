"""Index customer-supplied archives offline. No extraction or execution of macros or g-code."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import csv
from hashlib import sha256
import xml.etree.ElementTree as ET
import re
from collections import Counter
import cadquery as cq

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'Original Source Document'
OUT = ROOT / 'results/reference'
OUT.mkdir(exist_ok=True)
index, pads, boxes, sketches, topics = [], [], [], [], []
types = Counter()


def write(name, header, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def board(name, data):
    text = data.decode('utf8')
    for block in text.split('\n\t(footprint ')[1:]:
        ref, value = [re.search(r'\(property "' + key + r'" "([^"]*)"', block)[1]
                      for key in ['Reference', 'Value']]
        for pad in block.split('\n\t\t(pad ')[1:]:
            net = re.search(r'\(net "([^"]+)"', pad.split('\n\t\t)')[0])
            pads.append([name, ref, value, pad.split('"')[1], net[1] if net else 'NC'])


def cad(name, archive):
    document = ET.fromstring(archive.read('Document.xml'))
    for item in document.find('ObjectData'):
        key = item.get('name')
        if not re.fullmatch(r'(Body|Part|Solid|Fusion|Cut|Compound)\d*', key):
            continue
        props = item.find('Properties')
        shape = props.find('Property[@name="Shape"]/Part')
        if shape is None or not shape.get('file'):
            continue
        solid = cq.Shape.importBrep(BytesIO(archive.read(shape.get('file'))))
        if solid.isNull():
            continue
        b = solid.BoundingBox()
        label = props.find('Property[@name="Label"]/String').get('value')
        boxes.append([name, key, label, len(solid.Solids()), round(solid.Volume(), 3),
                      *[round(x, 3) for x in [b.xlen, b.ylen, b.zlen]]])


def read(path, data, depth=0):
    name = path.name
    ext = path.suffix.lower()
    if ext in ['.zip', '.fcstd', '.3mf', '.docx', '.fcstd1'] and data.startswith(b'PK'):
        with ZipFile(BytesIO(data)) as z:
            if ext in ('.fcstd', '.fcstd1'):
                cad(name, z)
            for file in z.infolist():
                if file.is_dir():
                    continue
                # Check CRC even on history and OS metadata. Do not publish private filenames.
                blob = z.read(file)
                sub = Path(file.filename)
                types[sub.suffix.lower() if len(sub.suffix) < 18 else 'other'] += 1
                if ext == '.docx' and file.filename == 'word/document.xml':
                    p = ET.fromstring(blob).findall('.//{*}p')
                    for n, para in enumerate(p, 1):
                        line = ''.join(v.text or '' for v in para.findall('.//{*}t'))
                        tags = [q for q in ['buck','converter','5.1v','ground','ina226','shunt',
                                            'splitter','watchdog','l293d','encoder','i2c','fuse',
                                            'battery','backplane','pwm','nrf24','telemetry']
                                if q in line.lower()]
                        if tags:
                            topics.append([name, n, '|'.join(tags)])
                if ext == '.zip' and not any(s.startswith('.') for s in sub.parts):
                    read(sub, blob, depth + 1)
    elif ext == '.kicad_pcb':
        board(name, data)
    elif ext == '.ino':
        s = data.decode('utf8', errors='replace')
        sketches.append([name, len(s.splitlines()), sha256(data).hexdigest(),
                         '|'.join(k for k in ['Wire.', 'Serial.', 'analogWrite', 'I2C', 'watchdog',
                                               'INA', 'RF24', 'TUTP', 'TIBA', 'EEPROM.', 'millis('] if k in s)])
    elif ext == '.svg':
        ET.fromstring(data)


if __name__ == '__main__':
    for f in sorted(SOURCE.iterdir()):
        if not f.is_file() or f.name.startswith('~$'):
            continue
        b = f.read_bytes()
        before = types.total()
        read(f, b)
        index.append([f.name, len(b), sha256(b).hexdigest(), types.total() - before])
    write('sources', 'file bytes sha256 members_including_nested', index)
    write('board-pads', 'board reference value pad net', sorted(pads))
    write('bodies', 'file feature label solids volume_mm3 bbox_x_mm bbox_y_mm bbox_z_mm', boxes)
    write('firmware', 'file lines sha256 features', sorted(sketches))
    write('topics', 'file xml_paragraph_1based tags', topics)
    print(len(index), types.total(), len(pads), len(boxes), len(sketches), len(topics))
