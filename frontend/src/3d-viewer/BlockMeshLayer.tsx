import * as THREE from "three";

import type { BlockClassification, RubbleBlock } from "../services/types";
import { toThreeVector } from "./coords";

const CLASSIFICATION_COLORS: Record<BlockClassification, number> = {
  RED: 0xef4444,
  AMBER: 0xf59e0b,
  GREEN: 0x10b981,
};

/**
 * Build Three.js Group containing simplified concrete rubble block meshes,
 * keystone highlights, defect wireframe cues, and click-inspection userData.
 */
export function buildBlockMeshGroup(
  blocks: RubbleBlock[],
  selectedBlockId: string | null
): THREE.Group {
  const group = new THREE.Group();
  group.name = "rubble-blocks";

  for (const block of blocks) {
    const { width, height, depth } = block.dimensions;
    const geometry = new THREE.BoxGeometry(width, height, depth);
    const isSelected = block.block_id === selectedBlockId;

    const material = new THREE.MeshStandardMaterial({
      color: CLASSIFICATION_COLORS[block.classification],
      transparent: true,
      opacity: isSelected ? 0.92 : 0.72,
      roughness: 0.55,
      metalness: 0.1,
      emissive: isSelected ? new THREE.Color(0x38bdf8) : new THREE.Color(0x000000),
      emissiveIntensity: isSelected ? 0.35 : 0,
    });

    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.copy(toThreeVector(block.center));
    mesh.userData = { blockId: block.block_id, block };
    group.add(mesh);

    // Edge outline; highlight keystones and blocks with concrete defects
    const edges = new THREE.EdgesGeometry(geometry);
    const edgeColor = isSelected
      ? 0x38bdf8
      : block.keystone
        ? 0xfca5a5
        : block.defects.length > 0
          ? 0xfde047
          : 0x1e293b;
    const lineMat = new THREE.LineBasicMaterial({ color: edgeColor });
    const wireframe = new THREE.LineSegments(edges, lineMat);
    wireframe.position.copy(mesh.position);
    group.add(wireframe);
  }

  return group;
}
