import { useEffect, useMemo, useState } from 'react'
import { RubbleViewer } from './taniya-components/taniya-RubbleViewer'
import {
  analyzeRemovals,
  loadScenario,
} from './taniya-services/taniya-structuralApi'
import type {
  BlockRemovalOutcome,
  BlockRemovalAnalysisResponse,
  RubbleScene,
} from './taniya-types'
import './taniya-App.css'

const SCENE_ID = 'synthetic_rubble_01'
const EMPTY_REMOVALS: BlockRemovalOutcome[] = []

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Unexpected application error.'
}

function App() {
  const [scene, setScene] = useState<RubbleScene | null>(null)
  const [result, setResult] = useState<BlockRemovalAnalysisResponse | null>(null)
  const [density, setDensity] = useState(2400)
  const [stiffness, setStiffness] = useState(1_000_000)
  const [gravity, setGravity] = useState(9.81)
  const [rescuerMass, setRescuerMass] = useState(200)
  const [loadedBlockId, setLoadedBlockId] = useState('B04')
  const [loadingScene, setLoadingScene] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true

    loadScenario(SCENE_ID)
      .then((loadedScene) => {
        if (!active) return
        setScene(loadedScene)
        const preferredBlock = loadedScene.blocks.find((block) => block.id === 'B04')
        setLoadedBlockId(preferredBlock?.id ?? loadedScene.blocks[0]?.id ?? '')
      })
      .catch((loadError: unknown) => {
        if (active) setError(errorMessage(loadError))
      })
      .finally(() => {
        if (active) setLoadingScene(false)
      })

    return () => {
      active = false
    }
  }, [])

  const solvedCount = useMemo(
    () => result?.removals.filter((removal) => removal.status === 'SOLVED').length ?? 0,
    [result],
  )
  const noPathCount = useMemo(
    () => result?.removals.filter((removal) => removal.status === 'NO_LOAD_PATH').length ?? 0,
    [result],
  )
  const keystoneCount = useMemo(
    () => result?.removals.filter((removal) => removal.is_keystone === true).length ?? 0,
    [result],
  )

  async function handleAnalyze() {
    if (!scene) return
    if (
      !Number.isFinite(density) ||
      density <= 0 ||
      !Number.isFinite(stiffness) ||
      stiffness <= 0 ||
      !Number.isFinite(gravity) ||
      gravity <= 0 ||
      !Number.isFinite(rescuerMass) ||
      rescuerMass < 0
    ) {
      setError('Enter valid positive density, stiffness, and gravity values, plus a non-negative load.')
      return
    }

    setError(null)
    setResult(null)
    setAnalyzing(true)
    try {
      const appliedLoadN = rescuerMass * gravity
      const analysis = await analyzeRemovals({
        scene,
        density_kg_m3: density,
        contact_stiffness_n_m: stiffness,
        gravity_m_s2: gravity,
        applied_loads_n:
          rescuerMass > 0 && loadedBlockId
            ? { [loadedBlockId]: appliedLoadN }
            : {},
      })
      setResult(analysis)
    } catch (analysisError: unknown) {
      setError(errorMessage(analysisError))
    } finally {
      setAnalyzing(false)
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="SUB-SURFACE home">
          <span className="brand-mark" aria-hidden="true">S</span>
          <span>SUB<span className="brand-divider">/</span>SURFACE</span>
        </a>
        <div className="topbar-status">
          <span className="status-dot" />
          LOCAL DEMO
        </div>
      </header>

      <section className="page-heading">
        <div>
          <p className="eyebrow">PC 3 · STRUCTURAL INTELLIGENCE</p>
          <h1>Rubble removal analysis</h1>
          <p className="page-subtitle">
            Explore a synthetic scene and compare the model response when each block is removed.
          </p>
        </div>
        <div className="mission-chip">
          <span className="mission-chip-label">SCENE</span>
          <span>{scene?.scene_id ?? SCENE_ID}</span>
        </div>
      </section>

      <section className="demo-notice" role="note">
        <span className="notice-icon" aria-hidden="true">!</span>
        <div>
          <strong>Prototype simulation — not real-world structural advice.</strong>
          <p>
            This demo uses a 1D vertical spring-network surrogate with synthetic input values.
            It is not a validated rubble or concrete-contact model.
          </p>
        </div>
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <strong>Could not complete the request.</strong>
          <span>{error}</span>
        </div>
      )}

      <section className="workspace-grid">
        <article className="panel scene-panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">SYNTHETIC SCENE</p>
              <h2>Block layout</h2>
            </div>
            <span className="block-count">
              {scene ? `${scene.blocks.length} BLOCKS` : 'LOADING'}
            </span>
          </div>
          <div className="viewer-wrap">
            {loadingScene && <div className="viewer-loading">Loading scene…</div>}
            {scene && <RubbleViewer scene={scene} removals={result?.removals ?? EMPTY_REMOVALS} />}
          </div>
          <div className="viewer-footer">
            <span><i className="legend-swatch legend-default" /> Scene block</span>
            <span><i className="legend-swatch legend-warning" /> No load path in model</span>
            <span className="viewer-help">Drag to orbit · Scroll to zoom</span>
          </div>
        </article>

        <aside className="panel controls-panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">MODEL INPUTS</p>
              <h2>Demo assumptions</h2>
            </div>
            <span className="assumption-badge">SYNTHETIC</span>
          </div>

          <div className="form-grid">
            <label>
              <span>Block density <small>kg/m³</small></span>
              <input
                type="number"
                min="1"
                step="50"
                value={density}
                onChange={(event) => setDensity(Number(event.target.value))}
              />
            </label>
            <label>
              <span>Support stiffness <small>N/m</small></span>
              <input
                type="number"
                min="1"
                step="10000"
                value={stiffness}
                onChange={(event) => setStiffness(Number(event.target.value))}
              />
            </label>
            <label>
              <span>Gravity <small>m/s²</small></span>
              <input
                type="number"
                min="0.01"
                step="0.01"
                value={gravity}
                onChange={(event) => setGravity(Number(event.target.value))}
              />
            </label>
            <label>
              <span>Extra load <small>kg equivalent</small></span>
              <input
                type="number"
                min="0"
                step="10"
                value={rescuerMass}
                onChange={(event) => setRescuerMass(Number(event.target.value))}
              />
            </label>
            <label className="full-width">
              <span>Apply extra load to</span>
              <select
                value={loadedBlockId}
                onChange={(event) => setLoadedBlockId(event.target.value)}
                disabled={!scene}
              >
                {scene?.blocks.map((block) => (
                  <option key={block.id} value={block.id}>{block.id}</option>
                ))}
              </select>
            </label>
          </div>

          <div className="load-note">
            Extra load is converted to force as mass × gravity and applied downward to the selected block.
          </div>

          <button
            className="analyze-button"
            type="button"
            onClick={handleAnalyze}
            disabled={!scene || loadingScene || analyzing}
          >
            {analyzing ? (
              <>
                <span className="spinner" />
                Running analysis…
              </>
            ) : (
              <>
                Analyze every removal
                <span aria-hidden="true">→</span>
              </>
            )}
          </button>
          <p className="button-caption">
            Runs one model case for each block in the scene.
          </p>
        </aside>
      </section>

      <section className="results-section">
        <div className="results-header">
          <div>
            <p className="panel-kicker">ANALYSIS OUTPUT</p>
            <h2>Removal cases</h2>
          </div>
          {result && (
            <span className="result-scene">
              {result.scene_id} <span>·</span> {result.analysis_model.replaceAll('_', ' ')}
            </span>
          )}
        </div>

        {!result ? (
          <div className="empty-results">
            <span className="empty-icon" aria-hidden="true">⌁</span>
            <strong>Ready to analyze</strong>
            <p>Run the demo to compare each block-removal case with the baseline.</p>
          </div>
        ) : (
          <>
            <div className="summary-cards">
              <div className="summary-card">
                <span>Cases solved</span>
                <strong>{solvedCount}</strong>
              </div>
              <div className="summary-card">
                <span>No load path</span>
                <strong>{noPathCount}</strong>
              </div>
              <div className="summary-card">
                <span>Over 5 cm threshold</span>
                <strong>{keystoneCount}</strong>
              </div>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Removed block</th>
                    <th>Model status</th>
                    <th>Max change</th>
                    <th>Most affected</th>
                    <th>5 cm rule</th>
                  </tr>
                </thead>
                <tbody>
                  {result.removals.map((removal) => (
                    <tr key={removal.removed_block_id}>
                      <td><span className="block-id">{removal.removed_block_id}</span></td>
                      <td>
                        <span className={`result-status status-${removal.status.toLowerCase().replaceAll('_', '-')}`}>
                          {removal.status.replaceAll('_', ' ')}
                        </span>
                        {removal.disconnected_block_ids.length > 0 && (
                          <small className="disconnected-note">
                            Disconnected: {removal.disconnected_block_ids.join(', ')}
                          </small>
                        )}
                      </td>
                      <td className="numeric-cell">
                        {removal.max_displacement_change_m === null
                          ? '—'
                          : `${(removal.max_displacement_change_m * 100).toFixed(2)} cm`}
                      </td>
                      <td>{removal.most_affected_block_id ?? '—'}</td>
                      <td>
                        {removal.is_keystone === null
                          ? 'Not evaluated'
                          : removal.is_keystone
                            ? 'Threshold crossed'
                            : 'Below threshold'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="result-caveat">
              These are outputs of the synthetic spring-network model only. “Below threshold” does not mean safe to remove.
            </p>
          </>
        )}
      </section>

      <footer className="page-footer">
        <span>SUB-SURFACE · STRUCTURAL INTELLIGENCE MVP</span>
        <span>Offline demo · Synthetic data · Human review required</span>
      </footer>
    </main>
  )
}

export default App
