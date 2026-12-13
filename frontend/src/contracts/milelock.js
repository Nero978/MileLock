import { Contract, ZeroAddress, getAddress, isAddress } from 'ethers'

export const chainId = 11155111n
export const explorer = 'https://sepolia.etherscan.io'
export const states = { open: 0, funded: 1, submitted: 2, disputed: 3, settled: 4 }

const errors = [
  'error Unauthorized()',
  'error InvalidInput()',
  'error InvalidState()',
  'error PaymentFailed()',
]
const interfaces = {
  ProjectRegistry: [
    'function projectCount() view returns (uint256)',
    'function milestoneCount() view returns (uint256)',
    'function getProject(uint256) view returns ((address client, address freelancer, address arbitrator, bool accepted, uint256 milestoneCount))',
    'function getTerms(uint256) view returns ((uint256 projectId, uint256 amount, uint64 dueAt, uint64 version, bytes32 scopeHash))',
    'function createProject(address, address) returns (uint256)',
    'function addMilestone(uint256, uint256, uint64, bytes32) returns (uint256)',
    'function acceptProject(uint256, uint256)',
    'event ProjectCreated(uint256 indexed projectId, address indexed client, address indexed freelancer)',
  ],
  MilestoneEscrow: [
    'function escrows(uint256) view returns (uint8 state, uint256 balance, bytes32 deliveryHash)',
    'function withdrawable(address) view returns (uint256)',
    'function fund(uint256, uint64) payable',
    'function submit(uint256, uint64, bytes32)',
    'function requestRework(uint256, bytes32)',
    'function approve(uint256, bytes32)',
    'function withdraw()',
    'event Withdrawal(address indexed account, uint256 amount)',
    'event Settled(uint256 indexed milestoneId, uint256 clientShare, uint256 freelancerShare)',
  ],
  ChangeOrderManager: [
    'function proposalCount() view returns (uint256)',
    'function proposals(uint256) view returns (uint256 milestoneId, uint256 amount, uint64 baseVersion, uint64 dueAt, bytes32 scopeHash, bool clientApproved, bool freelancerApproved, bool applied)',
    'function propose(uint256, uint256, uint64, bytes32) returns (uint256)',
    'function setApproval(uint256, bool)',
    'function applyChange(uint256) payable',
  ],
  DisputeResolution: [
    'function openDispute(uint256, bytes32)',
    'function submitEvidence(uint256, bytes32)',
    'function rule(uint256, uint256)',
    'event RulingIssued(uint256 indexed milestoneId, uint256 freelancerShare)',
  ],
}

export const contractNames = Object.keys(interfaces)

export function isDeployment(manifest) {
  return (
    manifest?.chainId === Number(chainId) &&
    contractNames.every((name) => {
      const address = manifest.contracts?.[name]
      return (
        typeof address === 'string' && isAddress(address) && getAddress(address) !== ZeroAddress
      )
    })
  )
}

export function getContracts(addresses, runner) {
  const [registry, escrow, changes, disputes] = contractNames.map(
    (name) => new Contract(addresses[name], [...interfaces[name], ...errors], runner),
  )
  return { registry, escrow, changes, disputes }
}

export async function readSettlement(provider, addresses, milestone, { kind, tx }) {
  if (kind !== 'approval' && kind !== 'ruling') return null

  const { escrow, disputes } = getContracts(addresses, provider)
  const source = kind === 'ruling' ? disputes : escrow
  const receipt = await provider.getTransactionReceipt(tx)
  if (
    receipt?.status !== 1 ||
    receipt.hash.toLowerCase() !== tx.toLowerCase() ||
    !receipt.to ||
    (receipt.to.toLowerCase() !== source.target.toLowerCase() &&
      !(kind === 'ruling' && receipt.type === 4))
  )
    return null

  function findEvent(contract, name) {
    const topic = contract.interface.getEvent(name).topicHash
    const events = receipt.logs
      .filter(
        (log) =>
          !log.removed &&
          log.address.toLowerCase() === contract.target.toLowerCase() &&
          log.topics[0] === topic,
      )
      .map((log) => contract.interface.parseLog(log).args)
      .filter((args) => args.milestoneId === milestone.id)
    return events.length === 1 ? events[0] : null
  }

  const settled = findEvent(escrow, 'Settled')
  if (!settled || settled.clientShare + settled.freelancerShare !== milestone.amount) return null
  if (
    kind === 'ruling'
      ? findEvent(disputes, 'RulingIssued')?.freelancerShare !== settled.freelancerShare
      : settled.clientShare !== 0n
  )
    return null
  return { tx, client: settled.clientShare, freelancer: settled.freelancerShare }
}

export function roleOf(project, address) {
  const account = address?.toLowerCase()
  return (
    ['client', 'freelancer', 'arbitrator'].find(
      (role) => project[role].toLowerCase() === account,
    ) ?? 'viewer'
  )
}

export function projectIdOf(value) {
  return typeof value === 'string' && /^[1-9]\d{0,77}$/.test(value) && BigInt(value) < 2n ** 256n
    ? BigInt(value)
    : null
}

export function createdProjectId(registry, receipt) {
  for (const log of receipt.logs) {
    if (log.address.toLowerCase() !== registry.target.toLowerCase()) continue
    const event = registry.interface.parseLog(log)
    if (event?.name === 'ProjectCreated') return event.args.projectId
  }
  return null
}

function idsEndingAt(high, limit) {
  const ids = []
  for (let id = high; id > 0n && ids.length < limit; id--) ids.push(id)
  return ids
}

export async function readProjectPage(registry, blockTag, before = null) {
  const count = await registry.projectCount({ blockTag })
  const end = before === null || before > count ? count : before
  const ids = idsEndingAt(end, 12)
  const projects = await Promise.all(
    ids.map(async (id) => ({
      id,
      ...(await registry.getProject(id, { blockTag })).toObject(),
    })),
  )
  const next = ids.at(-1) > 1n ? ids.at(-1) - 1n : null
  return { projects, next }
}

export async function readRecentTasks({ registry, escrow }, projects, address, blockTag) {
  const tasks = []
  const accepted = new Map()
  for (const project of projects) {
    const role = roleOf(project, address)
    if (role === 'viewer') continue
    if (project.accepted) accepted.set(project.id, role)
    else if (role === 'freelancer' && project.milestoneCount > 0n) {
      tasks.push({ projectId: project.id, action: 'accept' })
    }
  }
  if (!accepted.size) return tasks

  const count = await registry.milestoneCount({ blockTag })
  const milestones = await Promise.all(
    idsEndingAt(count, 24).map(async (id) => ({
      id,
      ...(await registry.getTerms(id, { blockTag })).toObject(),
    })),
  )
  const newestTasks = await Promise.all(
    milestones
      .filter(({ projectId }) => accepted.has(projectId))
      .map(async (milestone) => {
        const role = accepted.get(milestone.projectId)
        const { state } = await escrow.escrows(milestone.id, { blockTag })
        const action = {
          client: { [states.open]: 'fund', [states.submitted]: 'review' },
          freelancer: { [states.funded]: 'deliver' },
          arbitrator: { [states.disputed]: 'rule' },
        }[role][Number(state)]
        return action ? { projectId: milestone.projectId, milestoneId: milestone.id, action } : null
      }),
  )
  return [...tasks, ...newestTasks.filter(Boolean)]
}

// Use the existing getters so previously deployed escrow contracts work with the workspace.
export async function readProject({ registry, escrow, changes }, id, blockTag) {
  const [count, termsCount, proposalCount] = await Promise.all([
    registry.projectCount({ blockTag }),
    registry.milestoneCount({ blockTag }),
    changes.proposalCount({ blockTag }),
  ])
  if (id === null || id > count) return null

  const project = (await registry.getProject(id, { blockTag })).toObject()
  const milestones = []
  for (
    let high = termsCount;
    high > 0n && BigInt(milestones.length) < project.milestoneCount;
    high -= 16n
  ) {
    const terms = await Promise.all(
      idsEndingAt(high, 16).map(async (milestoneId) => ({
        id: milestoneId,
        ...(await registry.getTerms(milestoneId, { blockTag })).toObject(),
      })),
    )
    milestones.push(...terms.filter((item) => item.projectId === id))
  }
  milestones.reverse()

  // Older applied changes still define history, even after many unrelated proposals.
  const proposalsByMilestone = new Map(milestones.map(({ id }) => [id, []]))
  for (let high = proposalCount; high > 0n && milestones.length; high -= 16n) {
    const page = await Promise.all(
      idsEndingAt(high, 16).map(async (proposalId) => ({
        id: proposalId,
        ...(await changes.proposals(proposalId, { blockTag })).toObject(),
      })),
    )
    for (const proposal of page) proposalsByMilestone.get(proposal.milestoneId)?.push(proposal)
  }
  return {
    id,
    ...project,
    milestones: await Promise.all(
      milestones.map(async (milestone) => ({
        ...milestone,
        ...(await escrow.escrows(milestone.id, { blockTag })).toObject(),
        proposals: proposalsByMilestone.get(milestone.id),
      })),
    ),
  }
}
