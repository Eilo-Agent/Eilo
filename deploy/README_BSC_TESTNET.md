# Eilo Credit Escrow — BNB Smart Chain Testnet

This workflow deploys `EiloCreditEscrow` only to BNB Smart Chain Testnet (chain ID 97). It uses Foundry and submits source verification to Sourcify. BNB Chain lists chain ID 97 and its testnet RPC/explorer, and Sourcify lists chain 97 as verification-supported.

## Prerequisites

Install Foundry, then install the pinned OpenZeppelin Contracts dependency and compile:

```bash
forge install OpenZeppelin/openzeppelin-contracts@v5.6.1 --no-commit
forge build
```

Set deployment variables in your shell or a secret manager. Never commit a `.env` containing a private key.

- `DEPLOYER_PRIVATE_KEY` is required and must belong to a testnet-funded wallet. The script reads it from the environment; it is not placed in command-line arguments or source files.
- Set `DEPLOY_TEST_TOKEN=true` to deploy the faucet-style `MockSettlementToken` for test use. Leave it false and set `SETTLEMENT_ASSET=0x...` to use an existing testnet ERC-20 instead. The mock is freely mintable and must never be used in production.
- `ESCROW_ADMIN`, `SETTLEMENT_SIGNER`, and `TREASURER` are optional role addresses. If omitted, they default to the deployer. For a shared test environment, set them to wallets controlled by the project.
- `BSC_TESTNET_RPC_URL` is optional. The script defaults to BNB Chain's public testnet RPC.

## Simulate, then deploy and verify

Run a simulation first; this does not broadcast transactions:

```bash
./deploy/deploy_eilo_bsc_testnet.sh simulate
```

After reviewing the simulation and confirming that all role addresses and the token choice are correct, broadcast and verify:

```bash
./deploy/deploy_eilo_bsc_testnet.sh broadcast
```

The wrapper hard-codes chain ID 97, and the Solidity script reverts on any other chain. Foundry writes transaction receipts under `broadcast/DeployEiloCreditEscrow.s.sol/97/`. The wrapper extracts the created contract addresses and asks Sourcify to verify the mock token (if deployed) and escrow. It removes the script-specific Foundry cache on exit because Foundry may store sensitive environment values there. If verification is temporarily unavailable, retry with `forge verify-contract --chain 97 --verifier sourcify --rpc-url "$BSC_TESTNET_RPC_URL" --watch <address> <source-path>:<contract-name>`.

The local dry-run estimated about 0.0071 tBNB for a test-token plus escrow deployment at its simulated gas settings. Actual testnet fees vary; fund a disposable deployer with more than that estimate. The testnet tokens have no mainnet value.

## Trust and testnet caveats

This is an initial testnet deployment workflow, not an audited production deployment. A mock settlement token is freely mintable. The escrow's settlement signer still attests to off-chain usage and chooses an actual debit up to the user's signed reservation. Testnet deployments and tokens have no production value and may be reset by the network.

## References

- BNB Chain wallet configuration and testnet details: [https://docs.bnbchain.org/bnb-smart-chain/developers/wallet-configuration/](https://docs.bnbchain.org/bnb-smart-chain/developers/wallet-configuration/)
- Official BNB Chain testnet faucet instructions: [https://docs.bnbchain.org/bnb-smart-chain/developers/faucet/](https://docs.bnbchain.org/bnb-smart-chain/developers/faucet/)
- Foundry scripting and deployment verification: [https://www.getfoundry.sh/forge/scripting](https://www.getfoundry.sh/forge/scripting)
- Foundry contract verification options: [https://www.getfoundry.sh/reference/forge/verify-contract](https://www.getfoundry.sh/reference/forge/verify-contract)
- Sourcify supported chains: [https://docs.sourcify.dev/docs/chains/](https://docs.sourcify.dev/docs/chains/)
- BNB Chain Tycho/Cancun upgrade includes the `MCOPY` opcode: [https://forum.bnbchain.org/t/faq-about-tycho-hard-fork-cancun-on-bsc/2620](https://forum.bnbchain.org/t/faq-about-tycho-hard-fork-cancun-on-bsc/2620)
