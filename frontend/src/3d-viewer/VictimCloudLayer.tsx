import * as THREE from "three";

import type { DetectionResultResponse } from "../services/types";
import { toThreeVector } from "./coords";

/**
 * Build Three.js Group for the estimated victim marker and translucent uncertainty cloud.
 * Renders BLUE for confirmed human detection and AMBER for unverified acoustic localization.
 * Returns an empty group when no coordinates exist.
 */
export function buildVictimCloudGroup(
  detection: DetectionResultResponse | null
): THREE.Group {
  const group = new THREE.Group();
  group.name = "victim-cloud";

  if (!detection || !detection.coordinates) {
    return group;
  }

  const pos = toThreeVector(detection.coordinates);
  const highlightBlue = detection.detected || detection.survey_status === "POTENTIAL_DETECTION";
  const primaryColor = highlightBlue ? 0x38bdf8 : 0xf59e0b;
  const emissiveColor = highlightBlue ? 0x0284c7 : 0xb45309;
  const wireColor = highlightBlue ? 0x7dd3fc : 0xfcd34d;

  // Inner localization coordinate beacon
  const markerGeo = new THREE.SphereGeometry(0.18, 20, 20);
  const markerMat = new THREE.MeshStandardMaterial({
    color: primaryColor,
    emissive: new THREE.Color(emissiveColor),
    emissiveIntensity: 0.6,
  });
  const marker = new THREE.Mesh(markerGeo, markerMat);
  marker.position.copy(pos);
  group.add(marker);

  // Translucent 3D localization uncertainty ellipsoid (X=x, Y=z elevation, Z=y depth)
  const fallbackR = Math.max(0.25, detection.uncertainty_radius_m ?? 0.5);
  const ell = detection.uncertainty_ellipsoid_m;
  const rx = Math.max(0.25, ell?.x ?? fallbackR);
  const ry = Math.max(0.25, ell?.y ?? fallbackR);
  const rz = Math.max(0.25, ell?.z ?? fallbackR);

  const cloudGeo = new THREE.SphereGeometry(1, 24, 24);
  const cloudMat = new THREE.MeshBasicMaterial({
    color: primaryColor,
    transparent: true,
    opacity: 0.2,
    depthWrite: false,
  });
  const cloud = new THREE.Mesh(cloudGeo, cloudMat);
  cloud.position.copy(pos);
  cloud.scale.set(rx, rz, ry);
  group.add(cloud);

  const wireGeo = new THREE.WireframeGeometry(cloudGeo);
  const wireMat = new THREE.LineBasicMaterial({
    color: wireColor,
    transparent: true,
    opacity: 0.35,
  });
  const wire = new THREE.LineSegments(wireGeo, wireMat);
  wire.position.copy(pos);
  wire.scale.set(rx, rz, ry);
  group.add(wire);

  return group;
}
