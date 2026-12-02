// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {EiloCreditEscrow} from "../EiloCreditEscrow.sol";
import {MockSettlementToken} from "../test/MockSettlementToken.sol";

interface Vm {
    function envUint(string calldata name) external returns (uint256);
    function envOr(string calldata name, address defaultValue) external returns (address);
    function envOr(string calldata name, bool defaultValue) external returns (bool);
    function addr(uint256 privateKey) external returns (address);
    function startBroadcast(uint256 privateKey) external;
    function stopBroadcast() external;
}

/// @notice Deployment script restricted to BNB Smart Chain Testnet (chain ID 97).
contract DeployEiloCreditEscrow {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    error WrongChain(uint256 actualChainId);
    error MissingSettlementAsset();
    error ConflictingAssetConfiguration();
    error ZeroRoleAddress();

    function run() external returns (address assetAddress, address escrowAddress) {
        if (block.chainid != 97) revert WrongChain(block.chainid);

        uint256 deployerPrivateKey = vm.envUint("DEPLOYER_PRIVATE_KEY");
        address deployer = vm.addr(deployerPrivateKey);
        address admin = vm.envOr("ESCROW_ADMIN", deployer);
        address signer = vm.envOr("SETTLEMENT_SIGNER", deployer);
        address treasurer = vm.envOr("TREASURER", deployer);
        bool deployTestToken = vm.envOr("DEPLOY_TEST_TOKEN", false);
        assetAddress = vm.envOr("SETTLEMENT_ASSET", address(0));

        if (admin == address(0) || signer == address(0) || treasurer == address(0)) {
            revert ZeroRoleAddress();
        }
        if (deployTestToken && assetAddress != address(0)) revert ConflictingAssetConfiguration();
        if (!deployTestToken && assetAddress == address(0)) revert MissingSettlementAsset();

        vm.startBroadcast(deployerPrivateKey);
        if (deployTestToken) {
            assetAddress = address(new MockSettlementToken(deployer));
        }
        EiloCreditEscrow escrow = new EiloCreditEscrow(IERC20(assetAddress), admin, signer, treasurer);
        escrowAddress = address(escrow);
        vm.stopBroadcast();
    }
}
