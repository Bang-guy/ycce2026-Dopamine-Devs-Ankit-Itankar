import { useEffect, useRef, useState } from "react";
import { RotateCcw } from "lucide-react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import { StatusBadge } from "../components/StatusBadge";
import type {
  DetectionResultResponse,
  RoutePlanResponse,
  RubbleBlock,
  ShoringResponse,
  StructureAnalysisResponse,
} from "../services/types";
import { buildBlockMeshGroup } from "./BlockMeshLayer";
import { disposeObject3D } from "./coords";
import { buildRouteAndShoringGroup } from "./RouteAndShoringLayer";
import { buildVictimCloudGroup } from "./VictimCloudLayer";

interface RescueScene3DProps {
  detection: DetectionResultResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  routes: RoutePlanResponse | null;
}

export function RescueScene3D({
  detection,
  structure,
  shoring,
  routes,
}: RescueScene3DProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const dataLayerRef = useRef<THREE.Group | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);

  const [selectedBlock, setSelectedBlock] = useState<RubbleBlock | null>(null);

  // Initialize Three.js WebGL scene, OrbitControls, datum grid, and raycaster click handler once
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const width = container.clientWidth || 640;
    const height = container.clientHeight || 420;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x090d16);
    sceneRef.current = scene;

    const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 100);
    camera.position.set(7, 5.5, 7);
    cameraRef.current = camera;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.set(1.5, -1.0, -1.5);
    controls.update();
    controlsRef.current = controls;

    // Lighting & Datum Grid
    scene.add(new THREE.AmbientLight(0xffffff, 0.65));
    const dirLight = new THREE.DirectionalLight(0xe2e8f0, 0.9);
    dirLight.position.set(8, 12, 6);
    scene.add(dirLight);

    const grid = new THREE.GridHelper(16, 16, 0x334155, 0x1e293b);
    scene.add(grid);
    scene.add(new THREE.AxesHelper(2));

    const dataGroup = new THREE.Group();
    dataGroup.name = "mission-data-root";
    scene.add(dataGroup);
    dataLayerRef.current = dataGroup;

    // Click-to-inspect block via Raycaster
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const handleClick = (evt: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((evt.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((evt.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);

      const blocksGroup = dataGroup.getObjectByName("rubble-blocks");
      if (!blocksGroup) return;
      const hits = raycaster.intersectObjects(blocksGroup.children, false);
      const hitBlock = hits.find((h) => h.object.userData?.block)?.object.userData
        .block as RubbleBlock | undefined;
      setSelectedBlock(hitBlock ?? null);
    };
    renderer.domElement.addEventListener("click", handleClick);

    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth || 640;
      const h = container.clientHeight || 420;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", handleResize);

    let frameId = 0;
    const animate = () => {
      frameId = window.requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      window.cancelAnimationFrame(frameId);
      window.removeEventListener("resize", handleResize);
      renderer.domElement.removeEventListener("click", handleClick);
      controls.dispose();
      disposeObject3D(scene);
      renderer.dispose();
    };
  }, []);

  // Rebuild data layers cleanly whenever mission outputs or selection change
  useEffect(() => {
    const root = dataLayerRef.current;
    if (!root) return;

    while (root.children.length > 0) {
      const child = root.children[0];
      root.remove(child);
      disposeObject3D(child);
    }

    const blocks = structure?.blocks ?? [];
    root.add(buildBlockMeshGroup(blocks, selectedBlock?.block_id ?? null));
    root.add(buildVictimCloudGroup(detection));
    root.add(
      buildRouteAndShoringGroup(
        structure?.entry_holes ?? [],
        shoring?.locations ?? [],
        routes?.routes ?? []
      )
    );
  }, [detection, structure, shoring, routes, selectedBlock?.block_id]);

  const resetCamera = () => {
    if (!cameraRef.current || !controlsRef.current) return;
    cameraRef.current.position.set(7, 5.5, 7);
    controlsRef.current.target.set(1.5, -1.0, -1.5);
    controlsRef.current.update();
  };

  const hasAny3DData =
    (structure?.blocks.length ?? 0) > 0 ||
    Boolean(detection?.detected && detection.coordinates) ||
    (routes?.routes.length ?? 0) > 0;

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            3D Rubble & Rescue Environment (Three.js)
          </h3>
          <p className="text-xs text-slate-400">
            Drag to orbit • Scroll to zoom • Click a block to inspect structural metrics
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge tone="RED" label="RED / KEYSTONE" />
          <StatusBadge tone="AMBER" label="AMBER / UNCERTAIN" />
          <StatusBadge tone="GREEN" label="GREEN / CANDIDATE" />
          <StatusBadge tone="BLUE" label="VICTIM CLOUD" />
          <button
            type="button"
            onClick={resetCamera}
            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset View
          </button>
        </div>
      </div>

      <div className="relative">
        <div
          ref={containerRef}
          className="h-[360px] md:h-[420px] w-full overflow-hidden rounded-lg border border-slate-800 bg-[#090d16]"
        />
        {!hasAny3DData && (
          <div className="pointer-events-none absolute inset-x-4 top-4 rounded border border-amber-500/40 bg-slate-950/85 px-3 py-2 text-xs text-amber-200">
            No 3D rubble blocks, victim coordinates, or rescue routes recorded for this mission yet. Showing 16x16 m reference datum only.
          </div>
        )}
      </div>

      {selectedBlock && (
        <div className="rounded-lg border border-sky-500/50 bg-slate-950/80 p-3 text-xs space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono font-bold text-sky-300">
                Selected Block: {selectedBlock.block_id}
              </span>
              <StatusBadge
                tone={selectedBlock.classification}
                label={selectedBlock.classification}
              />
              {selectedBlock.keystone && (
                <StatusBadge tone="RED" label="KEYSTONE (>5 CM)" />
              )}
            </div>
            <button
              type="button"
              onClick={() => setSelectedBlock(null)}
              className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 text-[11px] text-slate-300 hover:bg-slate-800"
            >
              Clear
            </button>
          </div>
          <div className="grid gap-2 sm:grid-cols-4 text-slate-300">
            <div>
              Center:{" "}
              <span className="font-mono">
                ({selectedBlock.center.x}, {selectedBlock.center.y}, {selectedBlock.center.z}) m
              </span>
            </div>
            <div>
              Displacement:{" "}
              <span className="font-mono">
                {selectedBlock.displacement_cm !== null
                  ? `${selectedBlock.displacement_cm.toFixed(1)} cm`
                  : "N/A"}
              </span>
            </div>
            <div>
              Bearing Cap.:{" "}
              <span className="font-mono">
                {selectedBlock.residual_bearing_capacity_kpa !== null
                  ? `${selectedBlock.residual_bearing_capacity_kpa.toFixed(1)} kPa`
                  : "N/A"}
              </span>
            </div>
            <div>
              Defects:{" "}
              <span className="font-mono">
                {selectedBlock.defects.length > 0
                  ? selectedBlock.defects.map((d) => `${d.type} (${d.severity})`).join(", ")
                  : "None"}
              </span>
            </div>
          </div>
          {selectedBlock.notes && (
            <p className="text-slate-400">
              <strong>Assessment Reason:</strong> {selectedBlock.notes}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
