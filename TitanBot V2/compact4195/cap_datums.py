"""P60 face features shared between CadQuery and Blender, mm."""
BADGE_R = 4.32
FIELD_R = 3.55
FIELD_Z = 17.49
CROWN = 18.13

# Stock P60 finish. The recessed centre has the same pigment with a finer polish.
CAP_COLOR = "#17181b"
CAP_LINEAR = tuple(((int(CAP_COLOR[i:i+2],16)/255 + .055)/1.055)**2.4 for i in (1,3,5))
