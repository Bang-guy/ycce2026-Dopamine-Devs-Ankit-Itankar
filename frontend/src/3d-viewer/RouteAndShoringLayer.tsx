import * as THREE from "three";

import type {
  EntryHole,
  RescueRoute,
  ShoringLocation,
} from "../services/types";
import { toThreeVector } from "./coords";

/**
 * Build Three.js Group for entry holes, shoring props, and 3D candidate rescue routes.
 */
export function buildRouteAndShoringGroup(
  entryHoles: EntryHole[],
  shoringLocations: ShoringLocation[],
  routes: RescueRoute[]
): THREE.Group {
  const group = new THREE.Group();
  group.name = "routes-and-shoring";

  // Entry holes (cyan/emerald rings)
  for (const hole of entryHoles) {
    const pos = toThreeVector(hole.position);
    const ringGeo = new THREE.TorusGeometry(Math.max(0.25, hole.clearance_m * 0.4), 0.05, 10, 24);
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0x22d3ee,
      emissive: new THREE.Color(0x0891b2),
      emissiveIntensity: 0.4,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.copy(pos);
    group.add(ring);
  }

  // Shoring props (vertical yellow-green support cylinders extending from ground datum z=0)
  for (const prop of shoringLocations) {
    const top = toThreeVector(prop.position);
    const height = Math.max(0.4, Math.abs(top.y));
    const propGeo = new THREE.CylinderGeometry(0.08, 0.1, height, 12);
    const propMat = new THREE.MeshStandardMaterial({
      color: 0xa3e635,
      roughness: 0.4,
      metalness: 0.3,
    });
    const mesh = new THREE.Mesh(propGeo, propMat);
    mesh.position.set(top.x, top.y >= 0 ? height / 2 : -height / 2, top.z);
    group.add(mesh);
  }

  // 3D extraction routes (distinguish UNCERTAIN vs candidate routes)
  for (const route of routes) {
    if (route.waypoints.length < 2) continue;
    const points = route.waypoints.map((wp) => toThreeVector(wp));
    const lineGeo = new THREE.BufferGeometry().setFromPoints(points);

    const isUncertain = route.uncertain_geometry || route.risk_level === "UNCERTAIN";
    const lineColor = isUncertain
      ? 0xf59e0b
      : route.risk_level === "HIGH"
        ? 0xef4444
        : 0x34d399;

    if (isUncertain) {
      const dashedMat = new THREE.LineDashedMaterial({
        color: lineColor,
        dashSize: 0.25,
        gapSize: 0.15,
      });
      const line = new THREE.Line(lineGeo, dashedMat);
      line.computeLineDistances();
      group.add(line);
    } else {
      const solidMat = new THREE.LineBasicMaterial({ color: lineColor });
      group.add(new THREE.Line(lineGeo, solidMat));
    }

    // Waypoint node markers
    for (const pt of points) {
      const nodeGeo = new THREE.SphereGeometry(0.07, 10, 10);
      const nodeMat = new THREE.MeshBasicMaterial({ color: lineColor });
      const node = new THREE.Mesh(nodeGeo, nodeMat);
      node.position.copy(pt);
      group.add(node);
    }
  }

  return group;
}
