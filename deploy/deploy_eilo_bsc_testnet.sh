#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ACTION="${1:-simulate}"
RPC_URL="${BSC_TESTNET_RPC_URL:-https://data-seed-prebsc-1-s1.bnbchain.org:8545}"
BROADCAST_FILE="$ROOT_DIR/broadcast/DeployEiloCreditEscrow.s.sol/97/run-latest.json"

cd "$ROOT_DIR"
cleanup_sensitive_foundry_cache() {
  rm -rf "$ROOT_DIR/cache/DeployEiloCreditEscrow.s.sol/97"
}
trap cleanup_sensitive_foundry_cache EXIT

if ! command -v forge >/dev/null 2>&1; then
  echo "Foundry (forge) is required. Install Foundry, then run this script again." >&2
  exit 1
fi

forge build

case "$ACTION" in
  simulate)
    if [[ -z "${DEPLOYER_PRIVATE_KEY:-}" ]]; then
      echo "Set DEPLOYER_PRIVATE_KEY in the environment; do not commit it or paste it into source files." >&2
      exit 1
    fi
    forge script contracts/script/DeployEiloCreditEscrow.s.sol:DeployEiloCreditEscrow \
      --rpc-url "$RPC_URL" -vv
    ;;
  broadcast)
    if [[ -z "${DEPLOYER_PRIVATE_KEY:-}" ]]; then
      echo "Set DEPLOYER_PRIVATE_KEY in the environment; do not commit it or paste it into source files." >&2
      exit 1
    fi
    if [[ "${DEPLOY_TEST_TOKEN:-false}" != "true" && -z "${SETTLEMENT_ASSET:-}" ]]; then
      echo "Set SETTLEMENT_ASSET=0x... or explicitly set DEPLOY_TEST_TOKEN=true for the test-only mock." >&2
      exit 1
    fi

    forge script contracts/script/DeployEiloCreditEscrow.s.sol:DeployEiloCreditEscrow \
      --rpc-url "$RPC_URL" --broadcast --slow

    if [[ ! -s "$BROADCAST_FILE" ]]; then
      echo "Foundry broadcast receipt was not found at $BROADCAST_FILE" >&2
      exit 1
    fi

    mapfile -t CREATED_ADDRESSES < <(python3 - "$BROADCAST_FILE" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    deployment = json.load(f)

for tx in deployment.get("transactions", []):
    if tx.get("transactionType") == "CREATE" and tx.get("contractAddress"):
        print(tx["contractAddress"])
PY
)

    if [[ "${DEPLOY_TEST_TOKEN:-false}" == "true" ]]; then
      if [[ "${#CREATED_ADDRESSES[@]}" -ne 2 ]]; then
        echo "Expected mock token and escrow CREATE transactions in the Foundry receipt." >&2
        exit 1
      fi
      MOCK_TOKEN_ADDRESS="${CREATED_ADDRESSES[0]}"
      ESCROW_ADDRESS="${CREATED_ADDRESSES[1]}"
      echo "Mock settlement token: $MOCK_TOKEN_ADDRESS"
      forge verify-contract --chain 97 --verifier sourcify --rpc-url "$RPC_URL" --watch \
        "$MOCK_TOKEN_ADDRESS" contracts/test/MockSettlementToken.sol:MockSettlementToken
    else
      if [[ "${#CREATED_ADDRESSES[@]}" -ne 1 ]]; then
        echo "Expected one escrow CREATE transaction in the Foundry receipt." >&2
        exit 1
      fi
      ESCROW_ADDRESS="${CREATED_ADDRESSES[0]}"
    fi

    echo "EiloCreditEscrow: $ESCROW_ADDRESS"
    forge verify-contract --chain 97 --verifier sourcify --rpc-url "$RPC_URL" --watch \
      "$ESCROW_ADDRESS" contracts/EiloCreditEscrow.sol:EiloCreditEscrow
    echo "Explorer: https://testnet.bscscan.com/address/$ESCROW_ADDRESS"
    ;;
  *)
    echo "Usage: $0 [simulate|broadcast]" >&2
    exit 2
    ;;
esac
