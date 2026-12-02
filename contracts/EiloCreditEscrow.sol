// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {EIP712} from "@openzeppelin/contracts/utils/cryptography/EIP712.sol";
import {SignatureChecker} from "@openzeppelin/contracts/utils/cryptography/SignatureChecker.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/// @title EiloCreditEscrow
/// @notice Single-ERC20 prepaid credit escrow with signed reservations and batch settlement.
/// @dev The asset must be a trusted, non-rebasing, non-fee-on-transfer ERC-20.
///      Usage measurements and prices are produced off-chain. This contract only enforces
///      user-signed spending limits and settlement-signer authorization; it does not prove
///      that a usage receipt accurately describes an inference request.
contract EiloCreditEscrow is AccessControl, Pausable, ReentrancyGuard, EIP712 {
    using SafeERC20 for IERC20;

    bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");
    bytes32 public constant TREASURER_ROLE = keccak256("TREASURER_ROLE");

    uint256 public constant MAX_BATCH_SIZE = 50;
    uint256 public constant MAX_AUTHORIZATION_LIFETIME = 1 days;

    bytes32 private constant SPEND_AUTHORIZATION_TYPEHASH = keccak256(
        "SpendAuthorization(address user,bytes32 requestId,bytes32 serviceId,uint256 maxDebit,uint256 epoch,uint256 deadline)"
    );
    bytes32 private constant SETTLEMENT_RECEIPT_TYPEHASH = keccak256(
        "SettlementReceipt(bytes32 requestId,uint256 actualDebit,bytes32 usageHash)"
    );

    IERC20 public immutable settlementAsset;
    address public settlementSigner;

    /// @notice Total user credits, including amounts reserved for active requests.
    uint256 public totalCustomerLiability;
    /// @notice Total settled amounts available for withdrawal by a treasurer.
    uint256 public totalTreasuryLiability;
    /// @notice Total user credits currently locked in active reservations.
    uint256 public totalReservedCredit;

    mapping(address user => uint256 amount) public creditBalance;
    mapping(address user => uint256 amount) public reservedCredit;

    /// @notice Incremented by the user to revoke authorizations not yet reserved on-chain.
    mapping(address user => uint256 epoch) public authorizationEpoch;

    /// @notice Request IDs are single-use, whether settled or expired.
    mapping(bytes32 requestId => bool used) public usedRequestIds;
    mapping(bytes32 requestId => Reservation reservation) public reservations;

    struct SpendAuthorization {
        address user;
        bytes32 requestId;
        bytes32 serviceId;
        uint256 maxDebit;
        uint256 epoch;
        uint256 deadline;
    }

    struct Reservation {
        address user;
        bytes32 serviceId;
        uint256 maxDebit;
        uint256 deadline;
        bool active;
    }

    struct Settlement {
        bytes32 requestId;
        uint256 actualDebit;
        bytes32 usageHash;
    }

    error ZeroAddress();
    error ZeroAmount();
    error InvalidRecipient();
    error InvalidAuthorization();
    error AuthorizationExpired();
    error AuthorizationLifetimeTooLong();
    error RequestAlreadyUsed();
    error InsufficientAvailableCredit();
    error InvalidSettlementSignature();
    error BatchLengthMismatch();
    error InvalidBatchSize();
    error ReservationNotActive();
    error SettlementExceedsReservation();
    error ReservationNotExpired();
    error UnsupportedAssetBehavior();
    error InsufficientTreasuryLiability();

    event Deposited(address indexed payer, address indexed beneficiary, uint256 amount);
    event Withdrawn(address indexed user, address indexed recipient, uint256 amount);
    event AuthorizationEpochAdvanced(address indexed user, uint256 newEpoch);
    event ReservationCreated(
        bytes32 indexed requestId,
        address indexed user,
        bytes32 indexed serviceId,
        uint256 maxDebit,
        uint256 deadline
    );
    event ReservationReleased(bytes32 indexed requestId, address indexed user, uint256 releasedAmount);
    event SettlementApplied(
        bytes32 indexed requestId,
        address indexed user,
        bytes32 indexed serviceId,
        uint256 maxDebit,
        uint256 actualDebit,
        bytes32 usageHash
    );
    event TreasuryWithdrawal(address indexed recipient, uint256 amount);
    event SettlementSignerUpdated(address indexed oldSigner, address indexed newSigner);

    constructor(IERC20 settlementAsset_, address admin, address settlementSigner_, address treasurer)
        EIP712("Eilo Credit Escrow", "1")
    {
        if (
            address(settlementAsset_) == address(0) || admin == address(0) ||
            settlementSigner_ == address(0) || treasurer == address(0)
        ) revert ZeroAddress();

        settlementAsset = settlementAsset_;
        settlementSigner = settlementSigner_;

        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        _grantRole(TREASURER_ROLE, treasurer);
    }

    /// @notice Deposit settlement tokens and credit the caller.
    function deposit(uint256 amount) external nonReentrant whenNotPaused {
        _deposit(msg.sender, msg.sender, amount);
    }

    /// @notice Deposit settlement tokens for another account.
    function depositFor(address beneficiary, uint256 amount) external nonReentrant whenNotPaused {
        if (beneficiary == address(0)) revert ZeroAddress();
        _deposit(msg.sender, beneficiary, amount);
    }

    /// @notice Withdraw unreserved credit. Any such withdrawal invalidates unreserved signatures.
    function withdraw(uint256 amount, address recipient) external nonReentrant {
        if (recipient == address(0)) revert ZeroAddress();
        if (recipient == address(this)) revert InvalidRecipient();
        if (amount == 0) revert ZeroAmount();

        uint256 available = creditBalance[msg.sender] - reservedCredit[msg.sender];
        if (amount > available) revert InsufficientAvailableCredit();

        creditBalance[msg.sender] -= amount;
        totalCustomerLiability -= amount;
        _advanceAuthorizationEpoch(msg.sender);

        emit Withdrawn(msg.sender, recipient, amount);
        settlementAsset.safeTransfer(recipient, amount);
    }

    /// @notice Revoke signed authorizations that have not yet been reserved on-chain.
    /// @dev Existing on-chain reservations remain valid and must settle or expire.
    function revokeAuthorizations() external {
        _advanceAuthorizationEpoch(msg.sender);
    }

    /// @notice Lock a user-signed maximum amount before the gateway processes the request.
    /// @dev Can be submitted by a relayer. The EIP-712 signature binds the authorization to
    ///      this chain and this contract. Each requestId can only ever be reserved once.
    function reserve(SpendAuthorization calldata authorization, bytes calldata userSignature)
        external
        nonReentrant
        whenNotPaused
    {
        if (
            authorization.user == address(0) || authorization.requestId == bytes32(0) ||
            authorization.serviceId == bytes32(0) || authorization.maxDebit == 0
        ) revert InvalidAuthorization();
        if (authorization.deadline < block.timestamp) revert AuthorizationExpired();
        if (authorization.deadline > block.timestamp + MAX_AUTHORIZATION_LIFETIME) {
            revert AuthorizationLifetimeTooLong();
        }
        if (authorization.epoch != authorizationEpoch[authorization.user]) revert InvalidAuthorization();
        if (usedRequestIds[authorization.requestId]) revert RequestAlreadyUsed();

        bytes32 structHash = keccak256(
            abi.encode(
                SPEND_AUTHORIZATION_TYPEHASH,
                authorization.user,
                authorization.requestId,
                authorization.serviceId,
                authorization.maxDebit,
                authorization.epoch,
                authorization.deadline
            )
        );
        bytes32 digest = _hashTypedDataV4(structHash);
        if (!SignatureChecker.isValidSignatureNow(authorization.user, digest, userSignature)) {
            revert InvalidAuthorization();
        }
        // ERC-1271 wallets execute external code during validation. Recheck the epoch after
        // signature validation in case that wallet revoked authorizations during its callback.
        if (authorization.epoch != authorizationEpoch[authorization.user]) revert InvalidAuthorization();

        uint256 available = creditBalance[authorization.user] - reservedCredit[authorization.user];
        if (authorization.maxDebit > available) revert InsufficientAvailableCredit();

        usedRequestIds[authorization.requestId] = true;
        reservations[authorization.requestId] = Reservation({
            user: authorization.user,
            serviceId: authorization.serviceId,
            maxDebit: authorization.maxDebit,
            deadline: authorization.deadline,
            active: true
        });
        reservedCredit[authorization.user] += authorization.maxDebit;
        totalReservedCredit += authorization.maxDebit;

        emit ReservationCreated(
            authorization.requestId,
            authorization.user,
            authorization.serviceId,
            authorization.maxDebit,
            authorization.deadline
        );
    }

    /// @notice Apply signed usage receipts in a bounded batch.
    /// @dev Anyone may relay valid receipts. The signer controls the actual debit, but it can
    ///      never exceed the amount the user reserved. A zero debit releases the full reserve.
    function settleBatch(Settlement[] calldata settlements, bytes[] calldata signatures)
        external
        nonReentrant
    {
        uint256 length = settlements.length;
        if (length == 0 || length > MAX_BATCH_SIZE) revert InvalidBatchSize();
        if (length != signatures.length) revert BatchLengthMismatch();

        for (uint256 i; i < length; ++i) {
            Settlement calldata settlement = settlements[i];
            Reservation storage reservation = reservations[settlement.requestId];
            if (!reservation.active) revert ReservationNotActive();
            if (settlement.actualDebit > reservation.maxDebit) revert SettlementExceedsReservation();

            bytes32 structHash = keccak256(
                abi.encode(
                    SETTLEMENT_RECEIPT_TYPEHASH,
                    settlement.requestId,
                    settlement.actualDebit,
                    settlement.usageHash
                )
            );
            bytes32 digest = _hashTypedDataV4(structHash);
            if (!SignatureChecker.isValidSignatureNow(settlementSigner, digest, signatures[i])) {
                revert InvalidSettlementSignature();
            }

            address user = reservation.user;
            bytes32 serviceId = reservation.serviceId;
            uint256 maximum = reservation.maxDebit;

            reservation.active = false;
            reservedCredit[user] -= maximum;
            totalReservedCredit -= maximum;
            creditBalance[user] -= settlement.actualDebit;
            totalCustomerLiability -= settlement.actualDebit;
            totalTreasuryLiability += settlement.actualDebit;

            emit SettlementApplied(
                settlement.requestId,
                user,
                serviceId,
                maximum,
                settlement.actualDebit,
                settlement.usageHash
            );
        }
    }

    /// @notice Release a reservation if it was not settled before its signed deadline.
    /// @dev The request ID remains consumed, preventing delayed settlement or reuse.
    function releaseExpiredReservation(bytes32 requestId) external nonReentrant {
        Reservation storage reservation = reservations[requestId];
        if (!reservation.active) revert ReservationNotActive();
        if (block.timestamp <= reservation.deadline) revert ReservationNotExpired();

        reservation.active = false;
        reservedCredit[reservation.user] -= reservation.maxDebit;
        totalReservedCredit -= reservation.maxDebit;

        emit ReservationReleased(requestId, reservation.user, reservation.maxDebit);
    }

    /// @notice Withdraw settled proceeds. This does not touch customer-credit liabilities.
    function withdrawTreasury(address recipient, uint256 amount)
        external
        nonReentrant
        onlyRole(TREASURER_ROLE)
    {
        if (recipient == address(0)) revert ZeroAddress();
        if (recipient == address(this)) revert InvalidRecipient();
        if (amount == 0) revert ZeroAmount();
        if (amount > totalTreasuryLiability) revert InsufficientTreasuryLiability();

        totalTreasuryLiability -= amount;
        emit TreasuryWithdrawal(recipient, amount);
        settlementAsset.safeTransfer(recipient, amount);
    }

    function setSettlementSigner(address newSigner) external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (newSigner == address(0)) revert ZeroAddress();
        address oldSigner = settlementSigner;
        settlementSigner = newSigner;
        emit SettlementSignerUpdated(oldSigner, newSigner);
    }

    function pause() external onlyRole(PAUSER_ROLE) {
        _pause();
    }

    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _unpause();
    }

    /// @notice Customer credit that can be withdrawn or newly reserved immediately.
    function availableCredit(address user) external view returns (uint256) {
        return creditBalance[user] - reservedCredit[user];
    }

    function _deposit(address payer, address beneficiary, uint256 amount) private {
        if (amount == 0) revert ZeroAmount();

        uint256 beforeBalance = settlementAsset.balanceOf(address(this));
        settlementAsset.safeTransferFrom(payer, address(this), amount);
        uint256 received = settlementAsset.balanceOf(address(this)) - beforeBalance;
        if (received != amount) revert UnsupportedAssetBehavior();

        creditBalance[beneficiary] += received;
        totalCustomerLiability += received;
        emit Deposited(payer, beneficiary, received);
    }

    function _advanceAuthorizationEpoch(address user) private {
        uint256 newEpoch = ++authorizationEpoch[user];
        emit AuthorizationEpochAdvanced(user, newEpoch);
    }
}
