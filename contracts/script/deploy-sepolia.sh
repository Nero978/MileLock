#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

export FOUNDRY_ETH_RPC_URL="${SEPOLIA_RPC_URL:?Set SEPOLIA_RPC_URL}"
test "$(cast chain-id)" = 11155111 || {
  echo 'The RPC endpoint must be Ethereum Sepolia (11155111).' >&2
  exit 1
}

script='script/DeploySepolia.s.sol:DeploySepolia'
forge script "$script" --broadcast --confirmations 1
forge script "$script" --sig 'writeManifest()'
jq '{chainId, deployment, contracts: {ProjectRegistry, MilestoneEscrow, ChangeOrderManager, DisputeResolution}}' \
  out/sepolia-addresses.json > out/sepolia-deployment.json
