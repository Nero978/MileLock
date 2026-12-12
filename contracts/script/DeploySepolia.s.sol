// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {ChangeOrderManager, DisputeResolution, MilestoneEscrow, ProjectRegistry} from "../src/MileLock.sol";
import {MileLockDeployment} from "../src/MileLockDeployment.sol";

interface DeploymentVm {
    function broadcast(uint256 privateKey) external;
    function envUint(string calldata name) external view returns (uint256);
    function serializeAddress(string calldata objectKey, string calldata key, address value)
        external
        returns (string memory);
    function serializeUint(string calldata objectKey, string calldata key, uint256 value)
        external
        returns (string memory);
    function writeJson(string calldata json, string calldata path) external;
}

contract DeploySepolia {
    DeploymentVm private constant vm = DeploymentVm(address(uint160(uint256(keccak256("hevm cheat code")))));
    uint256 private constant SEPOLIA = 11155111;
    address private constant CREATE2_FACTORY = 0x4e59b44847b379578588920cA78FbF26c0B4956C;
    bytes32 private constant SALT = keccak256("milelock.sepolia");

    function run() external {
        address expected = deploymentAddress();
        if (expected.code.length > 0) return;

        vm.broadcast(vm.envUint("SEPOLIA_DEPLOYER_PRIVATE_KEY"));
        require(address(new MileLockDeployment{salt: SALT}()) == expected, "Unexpected deployment");
    }

    function writeManifest() external {
        address address_ = deploymentAddress();
        require(address_.code.length > 0, "MileLock is not deployed");

        MileLockDeployment deployment = MileLockDeployment(address_);
        ProjectRegistry registry = deployment.registry();
        MilestoneEscrow escrow = deployment.escrow();
        ChangeOrderManager changes = deployment.changes();
        DisputeResolution disputes = deployment.disputes();

        require(
            address(registry).code.length > 0 && address(escrow).code.length > 0 && address(changes).code.length > 0
                && address(disputes).code.length > 0,
            "Missing MileLock contract"
        );
        require(
            registry.changeOrders() == address(changes) && escrow.disputeResolution() == address(disputes)
                && escrow.registry() == registry && changes.escrow() == escrow && changes.registry() == registry
                && disputes.escrow() == escrow && disputes.registry() == registry,
            "MileLock bindings do not match"
        );

        vm.serializeAddress("deployment", "ProjectRegistry", address(registry));
        vm.serializeAddress("deployment", "MilestoneEscrow", address(escrow));
        vm.serializeAddress("deployment", "ChangeOrderManager", address(changes));
        vm.serializeAddress("deployment", "DisputeResolution", address(disputes));
        vm.serializeUint("deployment", "chainId", SEPOLIA);
        string memory json = vm.serializeAddress("deployment", "deployment", address_);
        vm.writeJson(json, "out/sepolia-addresses.json");
    }

    function deploymentAddress() private view returns (address) {
        require(block.chainid == SEPOLIA, "Expected Ethereum Sepolia (11155111)");
        require(CREATE2_FACTORY.code.length > 0, "Missing CREATE2 factory");
        bytes32 hash = keccak256(
            abi.encodePacked(hex"ff", CREATE2_FACTORY, SALT, keccak256(type(MileLockDeployment).creationCode))
        );
        return address(uint160(uint256(hash)));
    }
}
