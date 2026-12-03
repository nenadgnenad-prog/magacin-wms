"""
SMART WAREHOUSE — Blender Digital Twin asset builder
Run with:
  blender --background --python tools/build_realistic_warehouse.py
Exports:
  static/models/magacin.glb
Scene units are metres; warehouse footprint 60 x 50 m.
"""
import bpy, math, os, random
from mathutils import Vector
random.seed(17)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "static", "models", "magacin.glb")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0.0, rough=.55, noise=False):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=rough
    if noise:
        n=m.node_tree.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=32
        n.inputs["Detail"].default_value=3
        b=m.node_tree.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value=.16
        b.inputs["Distance"].default_value=.035
        m.node_tree.links.new(n.outputs["Fac"],b.inputs["Height"])
        m.node_tree.links.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

concrete=mat("Polished industrial concrete",(0.31,.34,.36),.12,.72,True)
wall=mat("Insulated wall panels",(.58,.63,.66),.18,.48,True)
roof=mat("Galvanized roof",(.32,.39,.44),.72,.38,True)
steel=mat("Structural steel",(.10,.16,.21),.82,.32)
blue=mat("Rack uprights safety blue",(.035,.16,.29),.68,.32)
orange=mat("Rack beams safety orange",(.95,.31,.045),.48,.36)
yellow=mat("Forklift industrial yellow",(.95,.57,.035),.28,.34)
black=mat("Rubber and dark trim",(.018,.023,.027),.02,.84)
wood=mat("Pallet timber",(.34,.19,.085),.0,.82,True)
card=mat("Kraft cartons",(.52,.36,.20),.0,.83,True)
wrap=mat("Stretch film",(.72,.82,.86),.05,.2)
glass=mat("Blue tinted glass",(.045,.20,.28),.48,.18)
white=mat("Truck white",(.78,.81,.82),.25,.34)
mark=mat("Safety yellow",(.98,.68,.04),.08,.48)
dock=mat("Dock rubber",(.055,.065,.07),.0,.8)

def cube(name, loc, scale, material, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft manufactured edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def cyl(name, loc, radius, depth, material, rot=(0,0,0), vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    bevel=o.modifiers.new("Edge bevel","BEVEL"); bevel.width=.018; bevel.segments=2
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def beam(name,a,b,r,material):
    d=Vector(b)-Vector(a); mid=(Vector(a)+Vector(b))/2
    o=cyl(name,mid,r,d.length,material)
    o.rotation_mode="QUATERNION"; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    return o

# Floor slab, walls, dock apron
cube("60m x 50m reinforced floor",(30,25,-.22),(60,50,.44),concrete,.08)
cube("Rear insulated wall",(30,49.7,6),(60,.45,12),wall)
cube("Left insulated wall",(.15,25,6),(.4,50,12),wall)
cube("Right insulated wall",(59.85,25,6),(.4,50,12),wall)
cube("Roof deck",(30,25,12.15),(60,50,.35),roof,.04)
# wall panel ribs and roof trusses
for x in range(2,60,2):
    cube("Wall vertical seam",(x,49.43,6),(.035,.025,11.5),steel,.005)
for x in range(0,61,10):
    beam("Roof truss lower chord",(x,2,11.4),(x,48,11.4),.09,steel)
    beam("Roof truss ridge",(x,2,12.0),(x,25,13.0),.075,steel)
    beam("Roof truss ridge",(x,25,13.0),(x,48,12.0),.075,steel)
    for y in range(4,48,4):
        beam("Roof truss web",(x,y,11.45),(x,y+2,12.5 if y<24 else 12.3),.035,steel)
# skylights and high bay lights
for y in (9,20,31,42):
    cube("Translucent rooflight",(30,y,12.35),(54,1.2,.08),glass,.03)
for x in range(5,60,10):
    for y in (8,22,36,46):
        cyl("LED high bay housing",(x,y,11.35),.32,.12,white)
        cube("LED diffuser",(x,y,11.27),(.48,.48,.045),white,.03)

# Loading docks on front wall; six doors and dock shelters
for i,x in enumerate((7,16,25,34,43,52),1):
    cube("Dock opening surround",(x,.42,2.25),(6.2,.55,4.6),steel,.08)
    cube("Roller shutter",(x,.07,2.25),(5.35,.12,4.0),wall,.025)
    for z in [0.5,1.0,1.5,2.0,2.5,3.0,3.5,4.0]:
        cube("Shutter slat",(x,.0,z),(5.25,.035,.035),steel,.008)
    cube("Dock bumper left",(x-2.85,-.2,.55),(.3,.55,1.1),dock)
    cube("Dock bumper right",(x+2.85,-.2,.55),(.3,.55,1.1),dock)
    cube("Dock leveller",(x,-1.15,.08),(5.6,2.4,.18),steel,.04)
    cube("Dock number plate",(x, -.03,4.75),(1.1,.08,.45),mark,.04)
    cube("Dock number dark inset",(x,-.085,4.75),(.9,.025,.25),black,.01)

# Safety lanes and floor markings
for x in (3,57):
    cube("Pedestrian safety lane",(x,25,.012),(.09,46,.018),mark,.004)
for y in (5,45):
    cube("Cross aisle marking",(30,y,.015),(54,.10,.02),mark,.004)

# 14 rack aisles, realistic frames, braces, beams, pallet loads
rack_xs=[7.0+i*3.45 for i in range(14)]
for ri,x in enumerate(rack_xs):
    for side in (-1,1):
        z=10.0 if side<0 else 14.0
        # 10 bays, 4 storage levels
        for bay in range(10):
            y=7.0+bay*4.05
            for xx in (x-.09,x+.09):
                for zz in (z-1.0,z+1.0):
                    cube("Rack upright",(xx,y,zz+2.6),(.12,.12,5.2),blue,.018)
                    cube("Foot plate",(xx,y,zz+.08),(.28,.30,.12),steel,.018)
            for level in range(4):
                h=z-.0+level*1.28
                for xx in (x-.09,x+.09):
                    cube("Rack orange load beam",(xx,y,h),( .15,3.8,.12),orange,.025)
                cube("Wire mesh shelf",(x,y,h-.12),(3.6,3.72,.035),steel,.008)
                # pallet and wrapped cartons at most locations
                if (bay+level+ri)%5 != 0:
                    px=x; py=y
                    cube("Timber pallet",(px,py,h+.12),(1.05,1.18,.16),wood,.025)
                    for dx in (-.38,0,.38):
                        cube("Pallet runner",(px+dx,py,h+.03),(.12,1.08,.12),wood,.012)
                    for dx in (-.25,.25):
                        for dy in (-.27,.27):
                            cube("Cardboard carton",(px+dx,py+dy,h+.67),(.47,.49,.92),card,.035)
                    # transparent film envelope
                    cube("Shrink wrapped pallet",(px,py,h+.67),(1.04,1.16,1.02),wrap,.025)
            # diagonal braces on back plane
            for level in range(3):
                z0=z+level*1.28+.2
                beam("Rack cross bracing",(x-.08,y-1.75,z0),(x+.08,y+1.75,z0+1.1),.025,steel)
                beam("Rack cross bracing",(x+.08,y-1.75,z0),(x-.08,y+1.75,z0+1.1),.025,steel)

# Guard rails and end-of-aisle protection
for x in rack_xs:
    for y in (5.0,47.0):
        cyl("Rack impact bollard",(x,y,.55),.16,1.1,mark)
        beam("Rack guard rail",(x-.7,y,.35),(x+.7,y,.35),.055,mark)

# Detailed forklifts in cross aisles
def forklift(x,y,heading=0):
    root=bpy.data.objects.new("Forklift vehicle",None); bpy.context.collection.objects.link(root)
    parts=[]
    def part(o):
        o.parent=root; parts.append(o); return o
    part(cube("Forklift chassis",(x,y,.72),(1.25,2.0,.52),yellow,.12))
    part(cube("Counterweight",(x,y+.78,.78),(1.15,.45,.72),yellow,.12))
    part(cube("Operator footwell",(x,y-.1,1.0),(.9,.9,.12),black,.04))
    # wheels with hubs
    for dx in (-.58,.58):
        for dy in (-.68,.72):
            w=part(cyl("Solid forklift tyre",(x+dx,y+dy,.48),.34,.22,black,(0,math.pi/2,0),32))
            part(cyl("Wheel hub",(x+dx*1.02,y+dy,.48),.16,.235,steel,(0,math.pi/2,0),24))
    # overhead guard
    for dx in (-.46,.46):
        part(cube("Overhead guard pillar",(x+dx,y-.18,1.75),(.07,.08,1.45),steel,.018))
        part(cube("Rear guard pillar",(x+dx,y+.48,1.75),(.07,.08,1.45),steel,.018))
    part(cube("Forklift roof",(x,y+.15,2.48),(1.05,1.0,.10),steel,.04))
    part(cube("Cabin seat",(x,y+.18,1.22),(.48,.45,.22),black,.08))
    part(cube("Mast outer rail",(x,y-1.03,1.65),(.12,.16,2.35),steel,.025))
    part(cube("Mast inner rail",(x+.20,y-1.05,1.65),(.08,.12,2.25),orange,.02))
    part(cube("Fork carriage",(x,y-1.16,.85),(1.0,.12,.25),steel,.025))
    for dx in (-.32,.32):
        part(cube("Steel fork tine",(x+dx,y-1.72,.48),(.13,1.25,.10),steel,.025))
    part(cube("Blue tinted windscreen",(x,y-.32,1.75),(.78,.035,.72),glass,.015))
    root.rotation_euler[2]=heading
    return root
forklift(4,15,.1); forklift(54,34,math.pi); forklift(30,6,0)

# Trucks backed into docks: tractor, wheels, chassis, trailer detail
def truck(x):
    cube("Trailer chassis",(x,-4.0,1.0),(2.5,9.5,.35),steel,.08)
    cube("Refrigerated trailer body",(x,-4.0,3.0),(2.55,9.1,3.7),white,.14)
    cube("Trailer roof rail",(x,-4.0,4.92),(2.62,9.2,.08),steel,.025)
    for dx in (-1.22,1.22):
        cube("Trailer vertical trim",(x+dx,-4.0,3.0),(.05,9.0,3.7),steel,.018)
    cube("Tractor cab",(x,-10.0,2.0),(2.45,2.3,2.9),white,.16)
    cube("Cab windscreen",(x,-11.17,2.55),(1.9,.035,1.0),glass,.04)
    cube("Front bumper",(x,-11.2,.75),(2.5,.22,.28),steel,.06)
    for dx in (-1.2,1.2):
        for yy in (-10.2,-7.5,-2.0):
            cyl("Truck tyre",(x+dx,yy,.65),.48,.28,black,(0,math.pi/2,0),32)
            cyl("Truck hub",(x+dx*1.02,yy,.65),.22,.30,steel,(0,math.pi/2,0),24)
    for yy in (-8.8,-5.0,-1.2):
        cube("Trailer side reflective strip",(x,-4.0,yy),(.025,8.4,.055),mark,.01)
for x in (7,25,43): truck(x)

# Fire exits, columns, wall-mounted equipment and emergency lights
for x in (3,15,30,45,57):
    cube("Structural column",(x,25,5.9),(.38,.38,11.8),steel,.04)
for y in (12,37):
    cube("Fire hose cabinet",(.42,y,1.5),(.12,.75,1.0),mark,.03)
    cube("Emergency exit sign",(1.0,y,3.0),(.08,.8,.25),green,.025)

# Origin / presentation camera
bpy.ops.object.camera_add(location=(76,-78,58))
cam=bpy.context.object; cam.name="SMART WAREHOUSE presentation camera"
target=Vector((30,23,4)); direction=target-cam.location
cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
cam.data.lens=48; bpy.context.scene.camera=cam
# camera stays in Blender file but excluded from GLB scene export
bpy.context.view_layer.objects.active=cam

# world and render settings
world=bpy.context.scene.world
world.color=(.18,.2,.23)
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(.34,.40,.46,1)
world.node_tree.nodes["Background"].inputs[1].default_value=.45
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x=1920; scene.render.resolution_y=1080; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
# select only warehouse geometry for GLB; hide camera from export
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type in {"MESH","EMPTY"} and obj != cam:
        obj.select_set(True)
bpy.context.view_layer.objects.active=None
bpy.ops.export_scene.gltf(filepath=OUT,export_format="GLB",use_selection=True,export_apply=True)
print("Exported SMART WAREHOUSE asset:",OUT)
