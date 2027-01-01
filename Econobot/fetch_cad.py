"""Obtain just the vendor archives required for a clean geometry rebuild."""
from urllib.request import urlopen
from mechanical import CACHE,supplier
sources=[
    ('nexus','L','https://www.nexusrobot.com/wp-content/uploads/2026/10/14209-set-left-right-models-r03-no-center-hub.zip'),
    ('m','motor','https://www.pololu.com/file/0J2042/Pololu%20Micro%20Metal%20Gearmotor%203D%20%28STEP%29%20Models.zip'),
    ('p','wifi','https://datasheets.raspberrypi.com/picow/PicoW-step.zip')]
if __name__=='__main__':
    from design import digest
    cam=CACHE/'timer.stl'
    if not cam.exists():
        with urlopen('https://raw.githubusercontent.com/m5stack/M5_Hardware/master/Products/U082%E2%80%91X_TimerCamera%E2%80%91X/Structures/TimerCamera-X.stl',timeout=90) as r:cam.write_bytes(r.read())
    assert digest(cam)=='379dbbac01fab76b708a66a1f239f62461cf46b645c73c9688e9d13d9ad4dcde'
    for code,device,url in sources:
        archive=CACHE/(code+'.zip')
        if not archive.exists():
            with urlopen(url,timeout=90) as stream:
                archive.write_bytes(stream.read())
        # supplier checks the archive hash before reading a single fixed STEP member.
        part=supplier(device)
        print(device,len(part.Solids()),'solids')
