#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

test_dir=$(mktemp -d)
anvil --chain-id 11155111 --hardfork cancun --accounts 0 --port 18545 > "$test_dir/anvil.log" 2>&1 &
anvil_pid=$!
trap 'kill "$anvil_pid" 2>/dev/null || true; wait "$anvil_pid" 2>/dev/null || true; rm -rf "$test_dir"' EXIT
export SEPOLIA_RPC_URL=http://127.0.0.1:18545
export FOUNDRY_ETH_RPC_URL="$SEPOLIA_RPC_URL"
export FOUNDRY_NO_STORAGE_CACHING=true
export FOUNDRY_BROADCAST="$test_dir/broadcast"
export FOUNDRY_CACHE_PATH="$test_dir/cache"

for attempt in {1..10}; do
  if cast block-number >/dev/null 2>&1; then break; fi
  echo "Waiting for Anvil ($attempt/10)"
  sleep 1
done
cast block-number >/dev/null
kill -0 "$anvil_pid"

# This wallet is funded on the local Anvil chain only.
wallet=$(cast wallet new --json)
deployer=$(jq -er '.data[0].address' <<< "$wallet")
SEPOLIA_DEPLOYER_PRIVATE_KEY=$(jq -er '.data[0].private_key' <<< "$wallet")
export SEPOLIA_DEPLOYER_PRIVATE_KEY
cast rpc anvil_setBalance "$deployer" 0x56BC75E2D63100000 >/dev/null
cast rpc anvil_mine 0x20 >/dev/null

bash script/deploy-sepolia.sh
jq -e '.chainId == 11155111 and (.contracts | length == 4)' out/sepolia-deployment.json >/dev/null
registry=$(jq -er '.contracts.ProjectRegistry' out/sepolia-deployment.json)
block=$(jq -er '.deploymentBlock' out/sepolia-deployment.json)
test "$(cast code "$registry" --block "$((block - 1))")" = 0x
test "$(cast code "$registry" --block "$block")" != 0x
cp out/sepolia-deployment.json "$test_dir/first-deployment.json"

cast rpc anvil_mine 0x12 >/dev/null
# A retry uses the same addresses and does not require the deployer key.
unset SEPOLIA_DEPLOYER_PRIVATE_KEY
bash script/deploy-sepolia.sh
cmp "$test_dir/first-deployment.json" out/sepolia-deployment.json
test "$(cast nonce "$deployer")" = 1
