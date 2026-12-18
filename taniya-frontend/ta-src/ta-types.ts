export interface Point3D {
  x: number
  y: number
  z: number
}

export interface RubbleBlock {
  id: string
  center: Point3D
  dimensions_m: [number, number, number]
  support_ids: string[]
}

export interface RubbleScene {
  mission_id: string
  scene_id: string
  blocks: RubbleBlock[]
}

export interface BlockRemovalOutcome {
  removed_block_id: string
  status: 'SOLVED' | 'NO_LOAD_PATH' | 'NO_REMAINING_BLOCKS'
  disconnected_block_ids: string[]
  post_removal_displacements_m: Record<string, number>
  max_displacement_change_m: number | null
  most_affected_block_id: string | null
  is_keystone: boolean | null
}

export interface BlockRemovalAnalysisRequest {
  scene: RubbleScene
  density_kg_m3: number
  contact_stiffness_n_m: number
  gravity_m_s2: number
  applied_loads_n: Record<string, number>
}

export interface BlockRemovalAnalysisResponse {
  mission_id: string
  scene_id: string
  analysis_model: string
  density_kg_m3: number
  contact_stiffness_n_m: number
  gravity_m_s2: number
  applied_loads_n: Record<string, number>
  baseline_displacements_m: Record<string, number>
  removals: BlockRemovalOutcome[]
  caveats: string[]
}
