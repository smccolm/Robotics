"""Inspect the compiled BB image and its interrupt map. No device connection."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from deck import ROOT,OUT,save


def inspect():
    suffix=".exe" if os.name=="nt" else ""
    tool="xtensa-esp32s3-elf-objdump"+suffix
    package=Path(os.environ.get("PLATFORMIO_CORE_DIR",Path.home()/".platformio"))
    objdump=shutil.which(tool) or package/"packages"/"toolchain-xtensa-esp32s3"/"bin"/tool
    fw=json.loads((OUT/"firmware-rtc.json").read_bytes())
    build=ROOT/".pio"/"build"/fw["environment"]
    assert fw["sha256"]==sha256((build/"firmware.bin").read_bytes()).hexdigest()
    def dump(*args):
        return subprocess.check_output([objdump,"-C",*args,build/"firmware.elf"],text=True)
    wanted={"checkPermit(void*)","guardRTC","bridgeFell()","opened()","RTCCNTL",
            "esp_timer_get_time","xPortEnterCriticalTimeout","vPortExitCritical"}
    symbols={}
    for line in dump("-t").splitlines():
        row=line.split()
        if len(row)>=5 and row[-1] in wanted:
            addr,name=row[0],row[-1]
            symbols[name]=dict(address=addr,section=row[-3],bytes=int(row[-2],16))
    assert set(symbols)==wanted,wanted-set(symbols)
    for key,data in symbols.items():
        if key=="RTCCNTL":assert data["address"]=="60008000"
        elif key=="guardRTC":assert data["section"]==".dram0.bss"
        else:assert data["section"]==".iram0.text",(key,data)
    calls={}
    for name in ("checkPermit(void*)","opened()","bridgeFell()"):
        item=symbols[name]
        begin=int(item["address"],16)
        code=dump("-d","--start-address="+str(begin),"--stop-address="+str(begin+item["bytes"]))
        entries=[]
        for line in code.splitlines():
            if not re.search(r"\bcallx?\d+\s",line):continue
            callee=re.search(r"<([^>]+)>",line)
            assert callee and callee[1] in symbols and symbols[callee[1]]["section"]==".iram0.text",line
            entries.append(callee[1])
        assert entries
        calls[name]=entries
    save("bb-image.json",dict(firmware=fw,sections=symbols,direct_calls=calls))


if __name__=="__main__":inspect()
