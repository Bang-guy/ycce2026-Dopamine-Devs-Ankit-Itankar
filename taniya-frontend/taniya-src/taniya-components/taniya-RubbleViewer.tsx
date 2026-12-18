import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import type { BlockRemovalOutcome, RubbleScene } from '../taniya-types'

interface RubbleViewerProps {
  scene: RubbleScene
  removals: BlockRemovalOutcome[]
}

function makeBlockLabel(text: string, color: string): {
  sprite: THREE.Sprite
  texture: THREE.CanvasTexture
} {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 96
  const context = canvas.getContext('2d')
  if (!context) throw new Error('Canvas labels are unavailable in this browser.')

  context.fillStyle = 'rgba(7, 17, 22, 0.9)'
  context.beginPath()
  context.roundRect(16, 12, 224, 72, 18)
  context.fill()
  context.strokeStyle = color
  context.lineWidth = 5
  context.stroke()
  context.fillStyle = '#f4f7f8'
  context.font = '600 36px Segoe UI, sans-serif'
  context.textAlign = 'center'
  context.textBaseline = 'middle'
  context.fillText(text, 128, 49)

  const texture = new THREE.CanvasTexture(canvas)
  const material = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthTest: false,
  })
  const sprite = new THREE.Sprite(material)
  sprite.renderOrder = 2
  return { sprite, texture }
}

export function RubbleViewer({ scene, removals }: RubbleViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const world = new THREE.Scene()
    world.background = new THREE.Color('#0b151a')
    const camera = new THREE.PerspectiveCamera(42, 1, 0.01, 1000)
    camera.up.set(0, 0, 1)

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    container.appendChild(renderer.domElement)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.07
    controls.enablePan = true

    world.add(new THREE.HemisphereLight('#d8e8ec', '#182327', 2.2))
    const keyLight = new THREE.DirectionalLight('#fff0d6', 3.2)
    keyLight.position.set(5, -4, 8)
    world.add(keyLight)

    const geometries: THREE.BufferGeometry[] = []
    const materials: THREE.Material[] = []
    const textures: THREE.Texture[] = []
    const resultsById = new Map(removals.map((removal) => [removal.removed_block_id, removal]))
    const sceneGroup = new THREE.Group()

    for (const block of scene.blocks) {
      const removal = resultsById.get(block.id)
      const color =
        removal?.status === 'NO_LOAD_PATH'
          ? '#e5a84b'
          : removal?.is_keystone
            ? '#d76658'
            : '#718c96'
      const geometry = new THREE.BoxGeometry(...block.dimensions_m)
      geometries.push(geometry)
      const material = new THREE.MeshStandardMaterial({
        color,
        roughness: 0.72,
        metalness: 0.08,
      })
      materials.push(material)

      const mesh = new THREE.Mesh(geometry, material)
      mesh.position.set(block.center.x, block.center.y, block.center.z)
      const edgeGeometry = new THREE.EdgesGeometry(geometry)
      const edgeMaterial = new THREE.LineBasicMaterial({ color: '#c9d8db' })
      geometries.push(edgeGeometry)
      materials.push(edgeMaterial)
      mesh.add(new THREE.LineSegments(edgeGeometry, edgeMaterial))
      sceneGroup.add(mesh)

      const label = makeBlockLabel(block.id, color)
      label.sprite.position.set(
        block.center.x,
        block.center.y,
        block.center.z + block.dimensions_m[2] / 2 + 0.16,
      )
      label.sprite.scale.set(0.62, 0.23, 1)
      textures.push(label.texture)
      materials.push(label.sprite.material)
      sceneGroup.add(label.sprite)
    }
    world.add(sceneGroup)

    const minX = Math.min(...scene.blocks.map((block) => block.center.x - block.dimensions_m[0] / 2))
    const maxX = Math.max(...scene.blocks.map((block) => block.center.x + block.dimensions_m[0] / 2))
    const minY = Math.min(...scene.blocks.map((block) => block.center.y - block.dimensions_m[1] / 2))
    const maxY = Math.max(...scene.blocks.map((block) => block.center.y + block.dimensions_m[1] / 2))
    const minZ = Math.min(...scene.blocks.map((block) => block.center.z - block.dimensions_m[2] / 2))
    const maxZ = Math.max(...scene.blocks.map((block) => block.center.z + block.dimensions_m[2] / 2))
    const center = new THREE.Vector3(
      (minX + maxX) / 2,
      (minY + maxY) / 2,
      (minZ + maxZ) / 2,
    )
    const span = Math.max(maxX - minX, maxY - minY, maxZ - minZ, 1)

    const grid = new THREE.GridHelper(span * 3, 24, '#32454b', '#1d3036')
    grid.rotation.x = Math.PI / 2
    grid.position.set(center.x, center.y, minZ - 0.06)
    world.add(grid)
    geometries.push(grid.geometry)
    if (Array.isArray(grid.material)) materials.push(...grid.material)
    else materials.push(grid.material)

    controls.target.copy(center)
    camera.position.set(
      center.x + span * 1.4,
      center.y - span * 2.1,
      center.z + span * 1.45,
    )
    camera.near = Math.max(span / 1000, 0.001)
    camera.far = span * 30
    camera.updateProjectionMatrix()
    controls.update()

    const resizeObserver = new ResizeObserver(() => {
      const width = container.clientWidth
      const height = container.clientHeight
      if (width === 0 || height === 0) return
      renderer.setSize(width, height)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
    })
    resizeObserver.observe(container)
    let animationFrame = 0
    const animate = () => {
      animationFrame = window.requestAnimationFrame(animate)
      controls.update()
      renderer.render(world, camera)
    }
    animate()

    return () => {
      window.cancelAnimationFrame(animationFrame)
      resizeObserver.disconnect()
      controls.dispose()
      geometries.forEach((geometry) => geometry.dispose())
      materials.forEach((material) => material.dispose())
      textures.forEach((texture) => texture.dispose())
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [scene, removals])

  return (
    <div
      className="rubble-viewer"
      ref={containerRef}
      role="img"
      aria-label={`Three-dimensional synthetic rubble scene ${scene.scene_id}`}
    />
  )
}
