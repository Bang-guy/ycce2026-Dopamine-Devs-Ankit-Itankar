import * as THREE from "three";

import type { Point3D } from "../services/types";

/**
 * Convert engineering Cartesian coordinates (x, y horizontal; z vertical elevation/depth)
 * into Three.js Y-up coordinates (X = x, Y = z, Z = -y).
 */
export function toThreeVector(pt: Point3D): THREE.Vector3 {
  return new THREE.Vector3(pt.x, pt.z, -pt.y);
}

/** Dispose all geometries and materials inside a Three.js Object3D subtree. */
export function disposeObject3D(root: THREE.Object3D): void {
  root.traverse((obj) => {
    if (obj instanceof THREE.Mesh || obj instanceof THREE.Line || obj instanceof THREE.Points) {
      obj.geometry.dispose();
      const mat = obj.material;
      if (Array.isArray(mat)) {
        mat.forEach((m) => m.dispose());
      } else {
        mat.dispose();
      }
    }
  });
}
