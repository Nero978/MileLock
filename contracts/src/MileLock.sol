// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

error Unauthorized();
error InvalidInput();
error InvalidState();
error PaymentFailed();

contract ProjectRegistry {
    struct Project {
        address client;
        address freelancer;
        address arbitrator;
        bool accepted;
        uint256 milestoneCount;
    }

    struct Terms {
        uint256 projectId;
        uint256 amount;
        uint64 dueAt;
        uint64 version;
        bytes32 scopeHash;
    }

    address private immutable deployer = msg.sender;
    address public changeOrders;
    uint256 public projectCount;
    uint256 public milestoneCount;
    mapping(uint256 => Project) private projects;
    mapping(uint256 => Terms) private milestones;

    event ProjectCreated(uint256 indexed projectId, address indexed client, address indexed freelancer);
    event ProjectAccepted(uint256 indexed projectId);
    event TermsRecorded(uint256 indexed milestoneId, uint64 version);
    event ChangeOrdersConfigured(address indexed manager);

    function setChangeOrders(address manager) external {
        if (msg.sender != deployer) revert Unauthorized();
        if (changeOrders != address(0)) revert InvalidState();
        if (manager == address(0) || manager.code.length == 0) revert InvalidInput();
        if (address(ChangeOrderManager(manager).registry()) != address(this)) revert InvalidInput();
        changeOrders = manager;
        emit ChangeOrdersConfigured(manager);
    }

    function createProject(address freelancer, address arbitrator) external returns (uint256 id) {
        if (
            freelancer == address(0) || arbitrator == address(0) || freelancer == msg.sender || arbitrator == msg.sender
                || arbitrator == freelancer
        ) revert InvalidInput();
        id = ++projectCount;
        projects[id] = Project(msg.sender, freelancer, arbitrator, false, 0);
        emit ProjectCreated(id, msg.sender, freelancer);
    }

    function acceptProject(uint256 projectId, uint256 expectedMilestones) external {
        Project storage project = projects[projectId];
        if (msg.sender != project.freelancer) revert Unauthorized();
        if (project.accepted || expectedMilestones == 0 || project.milestoneCount != expectedMilestones) {
            revert InvalidState();
        }
        project.accepted = true;
        emit ProjectAccepted(projectId);
    }

    function addMilestone(uint256 projectId, uint256 amount, uint64 dueAt, bytes32 scopeHash)
        external
        returns (uint256 id)
    {
        if (msg.sender != projects[projectId].client) revert Unauthorized();
        if (projects[projectId].accepted) revert InvalidState();
        if (amount == 0 || dueAt <= block.timestamp || scopeHash == bytes32(0)) revert InvalidInput();
        id = ++milestoneCount;
        ++projects[projectId].milestoneCount;
        milestones[id] = Terms(projectId, amount, dueAt, 1, scopeHash);
        emit TermsRecorded(id, 1);
    }

    function reviseTerms(uint256 id, uint64 version, uint256 amount, uint64 dueAt, bytes32 scopeHash) external {
        if (msg.sender != changeOrders) revert Unauthorized();
        Terms storage terms = milestones[id];
        if (terms.version == 0 || terms.version != version) revert InvalidState();
        if (amount < terms.amount || dueAt <= block.timestamp || scopeHash == bytes32(0)) {
            revert InvalidInput();
        }
        terms.amount = amount;
        terms.dueAt = dueAt;
        terms.scopeHash = scopeHash;
        emit TermsRecorded(id, ++terms.version);
    }

    function getProject(uint256 id) external view returns (Project memory) {
        if (projects[id].client == address(0)) revert InvalidInput();
        return projects[id];
    }

    function getTerms(uint256 id) external view returns (Terms memory) {
        if (milestones[id].version == 0) revert InvalidInput();
        return milestones[id];
    }
}

contract MilestoneEscrow {
    enum State {
        Open,
        Funded,
        Submitted,
        Disputed,
        Settled
    }

    struct Escrow {
        State state;
        uint256 balance;
        bytes32 deliveryHash;
    }

    ProjectRegistry public immutable registry;
    address private immutable deployer = msg.sender;
    address public disputeResolution;
    mapping(uint256 => Escrow) public escrows;
    mapping(address => uint256) public withdrawable;

    event Funded(uint256 indexed milestoneId, uint256 amount);
    event Delivered(uint256 indexed milestoneId, bytes32 deliveryHash);
    event ReworkRequested(uint256 indexed milestoneId);
    event Disputed(uint256 indexed milestoneId);
    event Settled(uint256 indexed milestoneId, uint256 clientShare, uint256 freelancerShare);
    event Withdrawal(address indexed account, uint256 amount);
    event DisputeResolutionConfigured(address indexed resolution);

    constructor(ProjectRegistry registry_) {
        if (address(registry_).code.length == 0) revert InvalidInput();
        registry = registry_;
    }

    function setDisputeResolution(address resolution) external {
        if (msg.sender != deployer) revert Unauthorized();
        if (disputeResolution != address(0)) revert InvalidState();
        if (resolution == address(0) || resolution.code.length == 0) revert InvalidInput();
        if (address(DisputeResolution(resolution).escrow()) != address(this)) revert InvalidInput();
        disputeResolution = resolution;
        emit DisputeResolutionConfigured(resolution);
    }

    function fund(uint256 id, uint64 expectedVersion) external payable {
        ProjectRegistry.Terms memory terms = registry.getTerms(id);
        ProjectRegistry.Project memory project = registry.getProject(terms.projectId);
        if (msg.sender != project.client) revert Unauthorized();
        if (
            !project.accepted || disputeResolution == address(0) || registry.changeOrders() == address(0)
                || escrows[id].state != State.Open || expectedVersion != terms.version
        ) {
            revert InvalidState();
        }
        if (msg.value != terms.amount) revert InvalidInput();
        escrows[id] = Escrow(State.Funded, msg.value, bytes32(0));
        emit Funded(id, msg.value);
    }

    function applyChange(uint256 id, uint256 newAmount) external payable {
        if (msg.sender != registry.changeOrders()) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.deliveryHash != bytes32(0)) revert InvalidState();
        if (escrow.state == State.Open && msg.value == 0) return;
        if (escrow.state != State.Funded || newAmount < escrow.balance) revert InvalidState();
        if (msg.value != newAmount - escrow.balance) revert InvalidInput();
        escrow.balance = newAmount;
        if (msg.value != 0) emit Funded(id, msg.value);
    }

    function submit(uint256 id, uint64 expectedVersion, bytes32 deliveryHash) external {
        ProjectRegistry.Terms memory terms = registry.getTerms(id);
        if (msg.sender != registry.getProject(terms.projectId).freelancer) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.state != State.Funded || expectedVersion != terms.version) revert InvalidState();
        if (deliveryHash == bytes32(0)) revert InvalidInput();
        escrow.deliveryHash = deliveryHash;
        escrow.state = State.Submitted;
        emit Delivered(id, deliveryHash);
    }

    function requestRework(uint256 id, bytes32 expectedDeliveryHash) external {
        ProjectRegistry.Project memory project = registry.getProject(registry.getTerms(id).projectId);
        if (msg.sender != project.client) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.state != State.Submitted || escrow.deliveryHash != expectedDeliveryHash) {
            revert InvalidState();
        }
        escrow.state = State.Funded;
        emit ReworkRequested(id);
    }

    function approve(uint256 id, bytes32 expectedDeliveryHash) external {
        ProjectRegistry.Project memory project = registry.getProject(registry.getTerms(id).projectId);
        if (msg.sender != project.client) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.state != State.Submitted || escrow.deliveryHash != expectedDeliveryHash) {
            revert InvalidState();
        }
        settle(id, project, escrow.balance);
    }

    function markDisputed(uint256 id) external {
        if (msg.sender != disputeResolution) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.deliveryHash == bytes32(0) || (escrow.state != State.Submitted && escrow.state != State.Funded)) {
            revert InvalidState();
        }
        escrow.state = State.Disputed;
        emit Disputed(id);
    }

    function resolve(uint256 id, uint256 freelancerShare) external {
        if (msg.sender != disputeResolution) revert Unauthorized();
        Escrow storage escrow = escrows[id];
        if (escrow.state != State.Disputed) revert InvalidState();
        if (freelancerShare > escrow.balance) revert InvalidInput();
        settle(id, registry.getProject(registry.getTerms(id).projectId), freelancerShare);
    }

    function withdraw() external {
        uint256 amount = withdrawable[msg.sender];
        if (amount == 0) revert InvalidState();
        withdrawable[msg.sender] = 0;
        emit Withdrawal(msg.sender, amount);
        (bool paid,) = payable(msg.sender).call{value: amount}("");
        if (!paid) revert PaymentFailed();
    }

    function settle(uint256 id, ProjectRegistry.Project memory project, uint256 freelancerShare) private {
        Escrow storage escrow = escrows[id];
        uint256 clientShare = escrow.balance - freelancerShare;
        escrow.balance = 0;
        escrow.state = State.Settled;
        withdrawable[project.client] += clientShare;
        withdrawable[project.freelancer] += freelancerShare;
        emit Settled(id, clientShare, freelancerShare);
    }
}

contract ChangeOrderManager {
    struct Proposal {
        uint256 milestoneId;
        uint256 amount;
        uint64 baseVersion;
        uint64 dueAt;
        bytes32 scopeHash;
        bool clientApproved;
        bool freelancerApproved;
        bool applied;
    }

    ProjectRegistry public immutable registry;
    MilestoneEscrow public immutable escrow;
    uint256 public proposalCount;
    mapping(uint256 => Proposal) public proposals;

    event Proposed(uint256 indexed proposalId, uint256 indexed milestoneId);
    event ApprovalSet(uint256 indexed proposalId, address indexed participant, bool approved);
    event Applied(uint256 indexed proposalId);

    constructor(MilestoneEscrow escrow_) {
        if (address(escrow_).code.length == 0) revert InvalidInput();
        escrow = escrow_;
        registry = escrow_.registry();
    }

    function propose(uint256 id, uint256 amount, uint64 dueAt, bytes32 scopeHash)
        external
        returns (uint256 proposalId)
    {
        ProjectRegistry.Terms memory terms = registry.getTerms(id);
        ProjectRegistry.Project memory project = registry.getProject(terms.projectId);
        bool isClient = msg.sender == project.client;
        bool isFreelancer = msg.sender == project.freelancer;
        if (!isClient && !isFreelancer) revert Unauthorized();
        if (!project.accepted) revert InvalidState();
        if (amount < terms.amount || dueAt <= block.timestamp || scopeHash == bytes32(0)) {
            revert InvalidInput();
        }
        proposalId = ++proposalCount;
        proposals[proposalId] = Proposal(id, amount, terms.version, dueAt, scopeHash, isClient, isFreelancer, false);
        emit Proposed(proposalId, id);
        emit ApprovalSet(proposalId, msg.sender, true);
    }

    function setApproval(uint256 proposalId, bool approved) external {
        Proposal storage proposal = proposals[proposalId];
        if (proposal.applied) revert InvalidState();
        ProjectRegistry.Project memory project = registry.getProject(registry.getTerms(proposal.milestoneId).projectId);
        if (msg.sender == project.client) {
            proposal.clientApproved = approved;
        } else if (msg.sender == project.freelancer) {
            proposal.freelancerApproved = approved;
        } else {
            revert Unauthorized();
        }
        emit ApprovalSet(proposalId, msg.sender, approved);
    }

    function applyChange(uint256 proposalId) external payable {
        Proposal storage proposal = proposals[proposalId];
        if (proposal.applied || !proposal.clientApproved || !proposal.freelancerApproved) {
            revert InvalidState();
        }
        uint256 id = proposal.milestoneId;
        if (msg.sender != registry.getProject(registry.getTerms(id).projectId).client) {
            revert Unauthorized();
        }
        proposal.applied = true;
        escrow.applyChange{value: msg.value}(id, proposal.amount);
        registry.reviseTerms(id, proposal.baseVersion, proposal.amount, proposal.dueAt, proposal.scopeHash);
        emit Applied(proposalId);
    }
}

contract DisputeResolution {
    ProjectRegistry public immutable registry;
    MilestoneEscrow public immutable escrow;

    event DisputeOpened(uint256 indexed milestoneId, address indexed participant);
    event EvidenceSubmitted(uint256 indexed milestoneId, address indexed participant, bytes32 evidenceHash);
    event RulingIssued(uint256 indexed milestoneId, uint256 freelancerShare);

    constructor(MilestoneEscrow escrow_) {
        if (address(escrow_).code.length == 0) revert InvalidInput();
        escrow = escrow_;
        registry = escrow_.registry();
    }

    function openDispute(uint256 id, bytes32 evidenceHash) external {
        requireParticipant(id);
        if (evidenceHash == bytes32(0)) revert InvalidInput();
        escrow.markDisputed(id);
        emit DisputeOpened(id, msg.sender);
        emit EvidenceSubmitted(id, msg.sender, evidenceHash);
    }

    function submitEvidence(uint256 id, bytes32 evidenceHash) external {
        requireParticipant(id);
        (MilestoneEscrow.State state,,) = escrow.escrows(id);
        if (state != MilestoneEscrow.State.Disputed) revert InvalidState();
        if (evidenceHash == bytes32(0)) revert InvalidInput();
        emit EvidenceSubmitted(id, msg.sender, evidenceHash);
    }

    function rule(uint256 id, uint256 freelancerShare) external {
        ProjectRegistry.Project memory project = registry.getProject(registry.getTerms(id).projectId);
        if (msg.sender != project.arbitrator) revert Unauthorized();
        escrow.resolve(id, freelancerShare);
        emit RulingIssued(id, freelancerShare);
    }

    function requireParticipant(uint256 id) private view {
        ProjectRegistry.Project memory project = registry.getProject(registry.getTerms(id).projectId);
        if (msg.sender != project.client && msg.sender != project.freelancer) revert Unauthorized();
    }
}
