// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {ChangeOrderManager, DisputeResolution, MilestoneEscrow, ProjectRegistry} from "./MileLock.sol";

// One deployment transaction creates the four application contracts and completes their one-time binding.
contract MileLockDeployment {
    ProjectRegistry public immutable registry;
    MilestoneEscrow public immutable escrow;
    ChangeOrderManager public immutable changes;
    DisputeResolution public immutable disputes;

    constructor() {
        registry = new ProjectRegistry();
        escrow = new MilestoneEscrow(registry);
        changes = new ChangeOrderManager(escrow);
        disputes = new DisputeResolution(escrow);
        registry.setChangeOrders(address(changes));
        escrow.setDisputeResolution(address(disputes));
    }
}
