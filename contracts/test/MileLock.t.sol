// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {
    ChangeOrderManager,
    DisputeResolution,
    InvalidInput,
    InvalidState,
    MilestoneEscrow,
    ProjectRegistry,
    Unauthorized
} from "../src/MileLock.sol";

interface Vm {
    function deal(address account, uint256 balance) external;
    function prank(address sender) external;
    function expectRevert(bytes4 selector) external;
}

contract MileLockTest {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    address private constant CLIENT = address(0xCA);
    address private constant FREELANCER = address(0xFB);
    address private constant ARBITRATOR = address(0xAB);
    bytes32 private constant SCOPE = keccak256("Initial scope");
    bytes32 private constant DELIVERY = keccak256("Delivery");
    bytes32 private constant EVIDENCE = keccak256("Evidence");

    ProjectRegistry private registry;
    MilestoneEscrow private escrow;
    ChangeOrderManager private changes;
    DisputeResolution private disputes;
    uint256 private milestoneId;
    uint64 private deadline;

    function setUp() public {
        registry = new ProjectRegistry();
        escrow = new MilestoneEscrow(registry);
        changes = new ChangeOrderManager(escrow);
        disputes = new DisputeResolution(escrow);
        registry.setChangeOrders(address(changes));
        escrow.setDisputeResolution(address(disputes));

        vm.deal(CLIENT, 10 ether);
        deadline = uint64(block.timestamp + 7 days);
        vm.prank(CLIENT);
        uint256 projectId = registry.createProject(FREELANCER, ARBITRATOR);
        vm.prank(CLIENT);
        milestoneId = registry.addMilestone(projectId, 1 ether, deadline, SCOPE);
        vm.prank(FREELANCER);
        registry.acceptProject(projectId, 1);
    }

    function testDeliveryApprovalAndWithdrawal() public {
        fundAndDeliver();

        vm.expectRevert(Unauthorized.selector);
        vm.prank(FREELANCER);
        escrow.approve(milestoneId, DELIVERY);

        vm.prank(CLIENT);
        escrow.approve(milestoneId, DELIVERY);
        vm.expectRevert(InvalidState.selector);
        vm.prank(CLIENT);
        escrow.approve(milestoneId, DELIVERY);

        require(escrow.withdrawable(FREELANCER) == 1 ether, "freelancer credit");
        vm.prank(FREELANCER);
        escrow.withdraw();
        require(FREELANCER.balance == 1 ether, "freelancer payment");
        require(escrow.withdrawable(FREELANCER) == 0, "withdrawn credit");
    }

    function testChangeRequiresBothApprovalsAndExactTopUp() public {
        vm.prank(CLIENT);
        escrow.fund{value: 1 ether}(milestoneId, 1);
        vm.prank(CLIENT);
        uint256 proposalId = changes.propose(milestoneId, 2 ether, deadline, keccak256("New scope"));

        vm.expectRevert(InvalidState.selector);
        vm.prank(CLIENT);
        changes.applyChange{value: 1 ether}(proposalId);

        vm.prank(FREELANCER);
        changes.setApproval(proposalId, true);
        vm.expectRevert(InvalidInput.selector);
        vm.prank(CLIENT);
        changes.applyChange(proposalId);
        require(registry.getTerms(milestoneId).version == 1, "unchanged before top-up");

        vm.prank(CLIENT);
        changes.applyChange{value: 1 ether}(proposalId);
        ProjectRegistry.Terms memory terms = registry.getTerms(milestoneId);
        require(terms.version == 2 && terms.amount == 2 ether, "revised terms");
        (, uint256 funded,) = escrow.escrows(milestoneId);
        require(funded == 2 ether, "updated balance");

        vm.expectRevert(InvalidState.selector);
        vm.prank(FREELANCER);
        escrow.submit(milestoneId, 1, DELIVERY);
        vm.prank(FREELANCER);
        escrow.submit(milestoneId, 2, DELIVERY);
    }

    function testDisputeBlocksApprovalAndSplitsBalance() public {
        fundAndDeliver();
        vm.prank(FREELANCER);
        disputes.openDispute(milestoneId, EVIDENCE);

        vm.expectRevert(InvalidState.selector);
        vm.prank(CLIENT);
        escrow.approve(milestoneId, DELIVERY);
        vm.expectRevert(Unauthorized.selector);
        vm.prank(CLIENT);
        disputes.rule(milestoneId, 0.6 ether);
        vm.expectRevert(InvalidInput.selector);
        vm.prank(ARBITRATOR);
        disputes.rule(milestoneId, 1.1 ether);

        vm.prank(ARBITRATOR);
        disputes.rule(milestoneId, 0.6 ether);
        require(escrow.withdrawable(FREELANCER) == 0.6 ether, "freelancer share");
        require(escrow.withdrawable(CLIENT) == 0.4 ether, "client share");
        vm.expectRevert(InvalidState.selector);
        vm.prank(ARBITRATOR);
        disputes.rule(milestoneId, 0.6 ether);
    }

    function testReworkCannotBlockDisputeOrReopenTerms() public {
        fundAndDeliver();
        vm.prank(CLIENT);
        escrow.requestRework(milestoneId, DELIVERY);

        vm.prank(CLIENT);
        uint256 proposalId = changes.propose(milestoneId, 2 ether, deadline, keccak256("New scope"));
        vm.prank(FREELANCER);
        changes.setApproval(proposalId, true);
        vm.expectRevert(InvalidState.selector);
        vm.prank(CLIENT);
        changes.applyChange{value: 1 ether}(proposalId);

        vm.prank(FREELANCER);
        disputes.openDispute(milestoneId, EVIDENCE);
        (MilestoneEscrow.State state,,) = escrow.escrows(milestoneId);
        require(state == MilestoneEscrow.State.Disputed, "disputed");
    }

    function fundAndDeliver() private {
        vm.prank(CLIENT);
        escrow.fund{value: 1 ether}(milestoneId, 1);
        vm.prank(FREELANCER);
        escrow.submit(milestoneId, 1, DELIVERY);
    }
}
