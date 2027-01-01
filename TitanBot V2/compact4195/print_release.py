"""Build a self-contained P60 shop folder. Never include the previous wheel."""
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
from .print_wheel import CAD, OUT
from .print_pack import verify
from . import test_print_wheel
import unittest

def digest(p):
    with p.open("rb") as f:
        hash=sha256()
        for chunk in iter(lambda:f.read(1024*1024),b""):
            hash.update(chunk)
    return hash.hexdigest()

def release():
    verify()
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_print_wheel)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise ValueError("P60 checks failed")
    files=sorted([p for p in OUT.iterdir() if p.suffix in {".step",".csv",".json",".png",".md"}]+
                 [p for p in CAD.iterdir() if p.suffix in {".stl",".step"}])
    for name in ("README.md","P60-FL-RR.step","P60-FR-RL.step","assembled.png","hubcap.png","pair.png","retention.png"):
        assert OUT/name in files
    manifest=OUT/"SHA256SUMS"
    manifest.write_text("".join(f"{digest(p)}  {p.relative_to(OUT).as_posix()}\n" for p in files),newline="\n")
    archive=OUT/"P60-print-kit.zip"
    temp=archive.with_suffix(".partial")
    with ZipFile(temp,"w",compression=ZIP_DEFLATED,compresslevel=5) as z:
        for p in files+[manifest]:
            z.write(p,"P60/"+p.relative_to(OUT).as_posix())
    with ZipFile(temp) as z:
        assert z.testzip() is None
        print(len(z.namelist()),"files",temp.stat().st_size,"bytes")
    temp.replace(archive)
    print(digest(archive),archive)

if __name__=="__main__":
    release()
