"""Render the same indexed PCB and wheel parts used by the Compact viewer."""
import bpy
import numpy as np
from hashlib import sha256
import math
from mathutils import Matrix
from compact4195.viewer_release import FAB, read, verify


def load(name, digest):
    data = (FAB/name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("Stale Compact geometry: " + name)
    return data


def triangles(name, points, faces, scale):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", (points*scale).astype(np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0,faces.size,3,dtype=np.int32))
    mesh.update()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(29))
    return mesh


class Installed:
    def __init__(self, scale):
        self.scale = scale
        self.info = verify()
        self.wheel = read("compact-wheels")
        self.buf = load("wheels.bin", self.info["wheels"])
        self.cache = {}
        self.cards = read("compact-cards")
        self.library = load("cards.bin",self.info["cards"])
        self.samples = {}
        self.masks = {}

    def wheel_part(self, name):
        key, pose = self.info["instances"][name]
        if key not in self.cache:
            n,size,low,step,off,idx,_ = self.wheel["geometry"][key]
            v = np.frombuffer(self.buf,"<u2",3*n,off).reshape(-1,3)*step+low
            t = np.frombuffer(self.buf,"<u2" if n<65536 else "<u4",size,idx).reshape(-1,3)
            mesh = triangles(key,v,t,self.scale)
            if key in self.wheel["normals"]:
                normals = np.frombuffer(self.buf,"<i2",3*n,self.wheel["normals"][key]).reshape(-1,3)/32767
                mesh.normals_split_custom_set_from_vertices(normals.tolist())
            self.cache[key] = mesh
        transform = Matrix([pose[:4],pose[4:8],pose[8:],(0,0,0,1)])
        transform.translation *= self.scale
        return self.cache[key],transform

    def board(self, name, group, setup, mat):
        if name=="AF01":
            info = read("compact-pcb")
            buf = load("pcb.bin",self.info["pcb"])
            transform = Matrix.Translation((0,0,self.info["deckZ"]*self.scale))
        else:
            key,pose = self.cards["mounts"][name]
            info = self.cards["boards"][key]
            buf = self.library
            transform = Matrix([pose[:4],pose[4:8],pose[8:],(0,0,0,1)])
            transform.translation *= self.scale
        # A thin transmitting outer coat lets the etched foil show through.
        # Only the exposed face and aperture walls shade the coat. Its inner
        # interface coincides with the foil, so a second skin would z-fight.
        color = info.get("color","#054639")
        if color not in self.masks:
            self.masks[color] = self.make_mask(mat,color)
        mask = self.masks[color]
        self.draw_layers(name,group,setup,mat,info,buf,mask,transform)

    @staticmethod
    def make_mask(mat,color):
        mask = mat(color,.06,.42,"mask")
        nt = mask.node_tree
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs[0].default_value = (.19,.75,.61,1)
        mix.inputs[0].default_value = .55
        nt.links.new(nt.nodes["Principled BSDF"].outputs[0],mix.inputs[1])
        nt.links.new(clear.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],nt.nodes["Material Output"].inputs[0])
        return mask

    def draw_layers(self, name, group, setup, mat, info, buf, mask, transform):
        scale = self.scale
        finishes = dict(Finish=mat("#dbab60",.76,.34,"foil"),Copper=mat("#e6a254",.78,.32,"foil"), SolderMask=mask,
                        Legend=mat("#f7f4dc",.02,.46), Dielectric=mat("#142b29",.04,.56,"glass"))
        plating = mat("#c47e47",.69,.33,"foil")
        edge = mat("#826d46",.05,.53,"glass")
        layers = list(info["layers"])
        if "finish" in info:
            idx,d,start = info["finish"]
            layers.append(dict(name="Contact",type="Finish",z=start+d/2,thickness=d,parts=[[idx,""]]))
        if "caps" in info:
            d = info["thickness"]
            layers.append(dict(name="Thermal fill",type="Finish",z=.0275,thickness=d+.055,
                               parts=[[info["caps"][0],""]]))
        for layer in layers:
            if not layer["parts"]:continue
            typ, z = layer["type"],layer["z"]
            direction = 1 if z>0 else -1
            dz = layer["thickness"]/2
            points, faces, materials = [], [], []
            offset = 0
            def add(t, material=0):
                faces.append(t+offset)
                materials.append(np.full(len(t),material,dtype=np.int32))
            for index,net in layer["parts"]:
                profile = (info["meshes"] if name=="AF01" else self.cards["meshes"])[index]
                n, nt, off = (profile[k] for k in ("points","indices","offset"))
                xy = np.frombuffer(buf,"<f4",2*n,off).reshape(-1,2)
                t = np.frombuffer(buf,"<u4",nt,off+8*n).reshape(-1,3).astype(np.int32)
                if not dz:
                    # Ink has no specified build height. Offset the drawing
                    # by one micron above the mask to avoid coincident rays.
                    points.append(np.column_stack((xy,np.full(n,direction*.001))))
                    add(t if direction>0 else t[:,::-1])
                    offset += n
                    continue
                points.extend(np.column_stack((xy,np.full(n,h))) for h in (dz,-dz))
                if typ!="SolderMask" or direction>0:
                    add(t)
                if typ!="SolderMask" or direction<0:
                    add(t[:,::-1]+n)
                sizes = np.frombuffer(buf,"<i4",profile["rings"],off+8*n+4*nt)
                ends = np.cumsum(np.abs(sizes))
                assert ends[-1]==n
                a = np.arange(n,dtype=np.int32)
                b = a+1
                b[ends-1] -= np.abs(sizes)
                sides = np.stack((a,a+n,b,b,a+n,b+n),axis=1).reshape(-1,3)
                add(sides)
                if typ=="Dielectric":
                    materials[-1] = np.repeat(np.where(sizes<0,1,2),2*np.abs(sizes))
                offset += 2*n
            label = name+"/"+layer["name"]
            mesh = triangles(label,np.vstack(points),np.vstack(faces),scale)
            obj = setup(label,mesh,finishes[typ],(0,0,0),omit=group=="roof")
            obj.matrix_world = transform @ Matrix.Translation((0,0,z*scale))
            if name!="AF01":
                key = self.cards["mounts"][name][0]
                owner,samples = self.samples.setdefault(key,(name,[]))
                if owner==name:
                    samples.append((obj,z))
            if typ=="Dielectric":
                mesh.materials.append(plating)
                mesh.materials.append(edge)
                mesh.polygons.foreach_set("material_index",np.concatenate(materials).astype(np.int32))
