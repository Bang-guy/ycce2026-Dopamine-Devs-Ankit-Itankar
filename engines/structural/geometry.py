import trimesh

from .models import RubbleBlock, RubbleScene


def block_to_mesh(block: RubbleBlock) -> trimesh.Trimesh:
    mesh = trimesh.creation.box(extents=block.dimensions_m)
    mesh.apply_translation(
        [block.center.x, block.center.y, block.center.z]
    )
    mesh.metadata.update({"block_id": block.id, "units": "m"})
    return mesh


def scene_to_mesh(scene: RubbleScene) -> trimesh.Scene:
    mesh_scene = trimesh.Scene(base_frame=scene.scene_id)
    mesh_scene.metadata.update(
        {"mission_id": scene.mission_id, "units": "m"}
    )

    for block in scene.blocks:
        mesh_scene.add_geometry(
            block_to_mesh(block),
            geom_name=block.id,
            node_name=block.id,
        )

    return mesh_scene
