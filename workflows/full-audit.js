export const meta = {
  name: 'full-audit',
  description: 'Audit a whole Roblox game: map its systems, audit each for exploits, data loss and performance in parallel, then have a second agent try to disprove every finding',
  phases: ['Map the game', 'Audit each system', 'Disprove findings', 'Report'],
}

// args (optional): { path: "src", max_systems: 8 }
const root = (args && args.path) || '.'
const maxSystems = Math.min((args && args.max_systems) || 8, 12)

phase('Map the game')
const map = await agent(
  `You are mapping a Roblox (Luau) project under "${root}" for an audit. Use the Dev Kit tools if available ` +
  `(rbx_project, rbx_remotes, rbx_graph, rbx_lint with summary=true), otherwise the scripts in the roblox-devkit plugin. ` +
  `Group the code into at most ${maxSystems} systems (for example: data saving, shop and purchases, combat, round logic, UI, admin). ` +
  `For each system list its files and its remotes. Do not audit yet.`,
  {
    label: 'map',
    schema: {
      type: 'object',
      required: ['systems'],
      properties: {
        systems: {
          type: 'array',
          items: {
            type: 'object',
            required: ['name', 'files'],
            properties: {
              name: { type: 'string' },
              files: { type: 'array', items: { type: 'string' } },
              remotes: { type: 'array', items: { type: 'string' } },
            },
          },
        },
      },
    },
  },
)

const systems = ((map && map.systems) || []).slice(0, maxSystems)
log(`Auditing ${systems.length} systems`)

const findingSchema = {
  type: 'object',
  required: ['findings'],
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['severity', 'location', 'problem', 'fix'],
        properties: {
          severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low'] },
          kind: { type: 'string', enum: ['security', 'data', 'performance', 'policy', 'correctness'] },
          location: { type: 'string' },
          problem: { type: 'string' },
          exploit: { type: 'string' },
          fix: { type: 'string' },
        },
      },
    },
  },
}

phase('Audit each system')
const audits = await pipeline(systems, system =>
  agent(
    `Audit the "${system.name}" system of a Roblox game. Files: ${system.files.join(', ')}. Remotes: ${(system.remotes || []).join(', ') || 'none listed'}. ` +
    `Read-only: do not edit anything. Follow the roblox-devkit skills rbx-security (use its server handler checklist), rbx-datastore and rbx-optimize. ` +
    `Run rbx_check on these files first and treat its lint findings as leads to confirm in the code. ` +
    `Report only findings you confirmed by reading the code. For security findings say what an attacker sends and gains. ` +
    `Location is file:line.`,
    { label: system.name, schema: findingSchema },
  ),
)

const candidates = []
audits.forEach((a, i) => {
  if (a && a.findings) a.findings.forEach(f => candidates.push({ system: systems[i].name, ...f }))
})
log(`${candidates.length} candidate findings`)

phase('Disprove findings')
const bySystem = systems.map(s => ({ name: s.name, findings: candidates.filter(c => c.system === s.name) })).filter(s => s.findings.length)
const verdicts = await pipeline(bySystem, group =>
  agent(
    `Another reviewer reported these findings in the "${group.name}" system of a Roblox game. Your job is to try to prove each one WRONG ` +
    `by reading the code at its location: is the argument really unvalidated, is the data path really reachable, is the loop really per frame? ` +
    `Read-only. Keep a finding only if you could not disprove it. Findings: ${JSON.stringify(group.findings)}`,
    {
      label: `verify ${group.name}`,
      schema: {
        type: 'object',
        required: ['kept', 'rejected'],
        properties: {
          kept: findingSchema.properties.findings,
          rejected: { type: 'array', items: { type: 'object', required: ['location', 'why'], properties: { location: { type: 'string' }, why: { type: 'string' } } } },
        },
      },
    },
  ),
)

const kept = []
const rejected = []
verdicts.forEach((v, i) => {
  if (!v) {
    // the verifier did not finish: report these as unverified instead of dropping them
    bySystem[i].findings.forEach(f => kept.push({ ...f, unverified: true }))
    return
  }
  ;(v.kept || []).forEach(f => kept.push({ system: bySystem[i].name, ...f }))
  ;(v.rejected || []).forEach(r => rejected.push({ system: bySystem[i].name, ...r }))
})

phase('Report')
const order = { critical: 0, high: 1, medium: 2, low: 3 }
kept.sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9))
return {
  systems: systems.map(s => s.name),
  findings: kept,
  rejected_after_verification: rejected,
  not_audited: (map && map.systems ? map.systems.length : 0) > systems.length ? 'Some systems were skipped because of max_systems.' : 'none',
  note: 'Findings marked unverified were not double-checked. Nothing was changed. This does not prove the game is secure.',
}
