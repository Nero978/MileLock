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
# CREATE2 retries may not broadcast a transaction. Find the first block
# with registry code, starting close to the tip for fresh deployments.
registry=$(jq -er '.ProjectRegistry' out/sepolia-addresses.json)
tip=$(cast block-number)
low=0
high=$((tip + 1))
probe=$tip
step=1
while (( high - low > 1 )); do
  code=$(cast code "$registry" --block "$probe")
  if [[ "$code" == 0x ]]; then
    low=$probe
  elif [[ "$code" =~ ^0x[[:xdigit:]]+$ ]]; then
    high=$probe
  else
    echo "Invalid registry code at block $probe" >&2
    exit 1
  fi
  if (( low == 0 && high > step )); then
    probe=$((high - step))
    step=$((step * 2))
  else
    probe=$(((high + low) / 2))
  fi
done
(( high <= tip )) || { echo 'Registry code missing at chain tip.' >&2; exit 1; }

jq --argjson deploymentBlock "$high" '{chainId, deployment, deploymentBlock: $deploymentBlock, contracts: {ProjectRegistry, MilestoneEscrow, ChangeOrderManager, DisputeResolution}}' \
  out/sepolia-addresses.json > out/sepolia-deployment.json
