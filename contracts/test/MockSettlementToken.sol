// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @notice Test-only, freely mintable token for disposable testnet deployments.
/// @dev Never use this token on mainnet or as a production settlement asset.
contract MockSettlementToken is ERC20 {
    constructor(address initialHolder) ERC20("Eilo Test Credit Token", "eTCT") {
        _mint(initialHolder, 1_000_000 ether);
    }

    /// @notice Faucet-style mint function for testing escrow deposits.
    function mint(address recipient, uint256 amount) external {
        _mint(recipient, amount);
    }
}
