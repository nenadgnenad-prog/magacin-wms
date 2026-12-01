"""Export originalnog Blender magacina u GLB za SMART WAREHOUSE.
Otvori magacin.blend u Blenderu, otvori ovaj fajl u Text Editor-u i izaberi Run Script.
Rezultat magacin.glb se čuva pored .blend fajla; kopiraj ga u magacin-wms/static/models/magacin.glb.
"""
import bpy
from pathlib import Path
if not bpy.data.filepath:
    raise RuntimeError("Prvo otvori magacin.blend.")
output_path = Path(bpy.data.filepath).resolve().parent / "magacin.glb"
scene = bpy.context.scene
scene.frame_set(scene.frame_start)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(
    filepath=str(output_path), export_format="GLB", use_selection=False,
    export_apply=True, export_animations=True, export_force_sampling=True,
    export_frame_range=True, export_nla_strips=True, export_yup=True,
    export_cameras=False, export_lights=False, export_materials="EXPORT",
    export_image_format="AUTO",
)
print("GLB exportovan:", output_path)
