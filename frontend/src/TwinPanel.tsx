import { useEffect, useState } from 'react'
import {
  ReactFlow, Background, Controls,
  MarkerType, Position
} from '@xyflow/react'
import type { Node, Edge } from '@xyflow/react'
import {
  Network, ShieldCheck, AlertTriangle,
  ArrowRight, RefreshCw
} from 'lucide-react'
import '@xyflow/react/dist/style.css'
import './TwinPanel.css'
import XRayScenario from './PremiumXRay'

type Plan = 'baseline' | 'improved'

interface Resource {
  id: string
  label: string
  kind: string
  demand?: number
  capacity?: number
  committed?: number
  shortfall?: number
}

interface TwinData {
  plan: Plan
  nodes: Resource[]
  edges: {
    id: string
    source: string
    target: string
    requested: number
  }[]
  summary: {
    declared_demand: number
    covered_capacity: number
    capacity_shortfall: number
    coverage_percent: number
  }
  findings: {
    provider: string
    requested: number
    available: number
    shortfall: number
  }[]
}

export default function TwinPanel({ api }: { api: string }) {
  const [plans, setPlans] = useState<Record<Plan, TwinData> | null>(null)
  const [plan, setPlan] = useState<Plan>('baseline')
  const [selected, setSelected] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      try {
        const results = await Promise.all(
          ['baseline', 'improved'].map(async p => {
            const response = await fetch(
              `${api}/api/twin?plan=${p}`,
              { signal: controller.signal }
            )
            if (!response.ok) throw new Error('API unavailable')
            return await response.json() as TwinData
          })
        )

        setPlans({
          baseline: results[0],
          improved: results[1]
        })
      } catch {
        if (!controller.signal.aborted) {
          setError('Unable to load digital twin. Check the backend.')
        }
      }
    }

    void load()
    return () => controller.abort()
  }, [api, retry])

  if (error) return (
    <div className="twin-panel">
      <p role="alert">{error}</p>
      <button onClick={() => {
        setError('')
        setRetry(n => n + 1)
      }}><RefreshCw size={16}/> Retry</button>
    </div>
  )

  if (!plans) return (
    <div className="twin-panel">Loading infrastructure model...</div>
  )

  const data = plans[plan]
  const summary = data.summary
  const selectedResource = data.nodes.find(n => n.id === selected)
  const improvement = plans.improved.summary.coverage_percent -
    plans.baseline.summary.coverage_percent

  const nodes: Node[] = data.nodes.map((n, index) => {
    const department = n.kind === 'department'
    const warning = (n.shortfall ?? 0) > 0

    return {
      id: n.id,
      type: department ? 'input' : 'output',
      position: {
        x: department ? 0 : 350,
        y: 30 + (index % 2) * 155
      },
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      data: {
        label: (
          <div className="resource-node">
            <small>{department ? 'DEPARTMENT' : 'SERVICE PROVIDER'}</small>
            <strong>{n.label}</strong>
            <span>
              {department
                ? `${n.demand} slots requested`
                : `${n.capacity} slots available`}
            </span>
            {!department && (
              <span className={warning ? 'warning-text' : 'healthy-text'}>
                {n.committed} committed
                {warning ? ` · ${n.shortfall} shortfall` : ''}
              </span>
            )}
          </div>
        )
      },
      style: {
        width: 215,
        background: warning ? '#30291e' : '#13263b',
        color: '#e2e8f0',
        border: `1px solid ${warning ? '#fbbf24' : '#39718d'}`,
        borderRadius: 12,
        padding: 14
      }
    }
  })

  const edges: Edge[] = data.edges.map(e => {
    const warning = data.nodes.some(
      n => n.id === e.target && (n.shortfall ?? 0) > 0
    )
    const color = warning ? '#fbbf24' : '#34d399'

    return {
      id: e.id,
      source: e.source,
      target: e.target,
      label: `${e.requested} slots`,
      type: 'smoothstep',
      animated: true,
      style: { stroke: color, strokeWidth: 2 },
      labelStyle: { fill: color, fontWeight: 600 },
      labelBgStyle: { fill: '#0b1525' },
      markerEnd: { type: MarkerType.ArrowClosed, color }
    }
  })

  function changePlan(value: Plan) {
    setPlan(value)
    setSelected(null)
  }

  return (
    <section className="twin-panel" id="shared-fate">
      <div className="twin-heading">
        <div>
          <div className="twin-kicker">
            <Network size={15}/> SIGNATURE INTELLIGENCE
          </div>
          <h2>Shared-Fate X-Ray</h2>
          <p>Reveal common failure domains in the 72-hour Lucknow exercise, then compare the separate daily commitment model below.</p>
        </div>
        <div className="plan-switch">
          <button
            className={plan === 'baseline' ? 'active-plan' : ''}
            aria-pressed={plan === 'baseline'}
            onClick={() => changePlan('baseline')}>
            Original plan
          </button>
          <button
            className={plan === 'improved' ? 'active-plan' : ''}
            aria-pressed={plan === 'improved'}
            onClick={() => changePlan('improved')}>
            Improved plan
          </button>
        </div>
      </div>

      <XRayScenario api={api}/>
      <h3>Daily resource commitments</h3>
      <p className="graph-hint">Original/improved controls compare the separate commitment graph below; the X-Ray above uses the advanced winter scenario.</p>
      <div className="twin-metrics">
        <div>
          <small>Requested capacity</small>
          <strong>{summary.declared_demand}</strong>
        </div>
        <div>
          <small>Covered capacity</small>
          <strong>{summary.covered_capacity}</strong>
        </div>
        <div>
          <small>Capacity shortfall</small>
          <strong className={summary.capacity_shortfall > 0
            ? 'warning-text' : 'healthy-text'}>
            {summary.capacity_shortfall}
          </strong>
        </div>
        <div>
          <small>Modeled coverage</small>
          <strong>{summary.coverage_percent}%</strong>
        </div>
      </div>

      <div className="twin-graph">
        <ReactFlow
          key={plan}
          defaultNodes={nodes}
          defaultEdges={edges}
          fitView
          fitViewOptions={{ padding: 0.15, maxZoom: 1.2 }}
          
          nodesConnectable={false}
          edgesReconnectable={false}
          deleteKeyCode={null}
          onNodeClick={(_, node) => setSelected(node.id)}
          onPaneClick={() => setSelected(null)}
        >
          <Background gap={20} color="#29415a"/>
          <Controls showInteractive={false}/>
        </ReactFlow>
      </div>

      <p className="graph-hint">
        Drag nodes to explore. Click a node for details.
        Layout changes do not modify the assessment.
      </p>

      {selectedResource && (
        <div className="resource-detail">
          <strong>{selectedResource.label}</strong>
          <span>
            {selectedResource.kind === 'department'
              ? `Requested: ${selectedResource.demand} slots/day`
              : `Available: ${selectedResource.capacity} · Committed: ${selectedResource.committed} · Shortfall: ${selectedResource.shortfall}`}
          </span>
        </div>
      )}

      {data.findings.map(f => (
        <div className="twin-alert" key={f.provider}>
          <AlertTriangle size={22}/>
          <div>
            <strong>Overlapping capacity commitments</strong>
            <p>{f.provider}: {f.requested} requested slots,
              but only {f.available} available.
              Shortfall: {f.shortfall} slots/day.</p>
          </div>
        </div>
      ))}

      {data.findings.length === 0 && (
        <div className="twin-success">
          <ShieldCheck size={22}/>
          No overlapping commitments detected in this model.
        </div>
      )}

      <div className="twin-comparison">
        <div>
          <small>Original coverage</small>
          <strong>{plans.baseline.summary.coverage_percent}%</strong>
        </div>
        <ArrowRight size={24}/>
        <div>
          <small>Improved coverage</small>
          <strong className="healthy-text">
            {plans.improved.summary.coverage_percent}%
          </strong>
        </div>
        <div>
          <small>Improvement</small>
          <strong className="healthy-text">
            +{improvement.toFixed(1)} pp
          </strong>
        </div>
      </div>

      <p className="twin-note">
        Backend-calculated results · Synthetic appointment capacity ·
        Not a real hospital safety assessment.
      </p>
    </section>
  )
}
