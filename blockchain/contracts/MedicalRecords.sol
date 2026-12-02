// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title MedicalRecords
 * @notice Tamper-evident registry for pseudonymous diagnostic record hashes.
 * @dev Never stores PII, raw medical images, or full clinical reports on-chain.
 *      Only cryptographic hashes (SHA-256) and pseudonymous bytes32 identifiers are persisted.
 */
contract MedicalRecords {
    address public admin;

    struct Organization {
        bytes32 orgId;
        string name;
        bool active;
        uint256 registeredAt;
    }

    struct DoctorAuth {
        bool authorized;
        bytes32 orgId;
        uint256 updatedAt;
    }

    struct RecordMetadata {
        bytes32 recordId;
        bytes32 patientPseudoIdHash;
        bytes32 recordHash;
        bytes32 modelVersionHash;
        bytes32 orgId;
        address submittedBy;
        uint256 timestamp;
        bool exists;
    }

    mapping(bytes32 => Organization) private organizations;
    mapping(address => DoctorAuth) private doctors;
    mapping(bytes32 => RecordMetadata) private records;
    mapping(bytes32 => bytes32[]) private patientRecordIndex;
    bytes32[] private allRecordIds;

    event OrganizationRegistered(
        bytes32 indexed orgId,
        string name,
        uint256 timestamp
    );
    event OrganizationStatusChanged(
        bytes32 indexed orgId,
        bool active,
        uint256 timestamp
    );
    event DoctorAuthorized(
        address indexed doctor,
        bytes32 indexed orgId,
        uint256 timestamp
    );
    event DoctorRevoked(
        address indexed doctor,
        bytes32 indexed orgId,
        uint256 timestamp
    );
    event MedicalRecordStored(
        bytes32 indexed recordId,
        bytes32 indexed patientPseudoIdHash,
        bytes32 recordHash,
        bytes32 modelVersionHash,
        bytes32 indexed orgId,
        address submittedBy,
        uint256 timestamp
    );
    event MedicalRecordVerified(
        bytes32 indexed recordId,
        bytes32 providedHash,
        bool integrityValid,
        address verifier,
        uint256 timestamp
    );

    error UnauthorizedAdmin(address caller);
    error UnauthorizedDoctor(address caller);
    error InvalidInput(string reason);
    error OrganizationAlreadyExists(bytes32 orgId);
    error OrganizationNotActive(bytes32 orgId);
    error RecordAlreadyExists(bytes32 recordId);
    error RecordNotFound(bytes32 recordId);

    modifier onlyAdmin() {
        if (msg.sender != admin) {
            revert UnauthorizedAdmin(msg.sender);
        }
        _;
    }

    modifier onlyAuthorizedDoctor() {
        DoctorAuth memory auth = doctors[msg.sender];
        if (!auth.authorized || !organizations[auth.orgId].active) {
            revert UnauthorizedDoctor(msg.sender);
        }
        _;
    }

    constructor() {
        admin = msg.sender;
    }

    function registerOrganization(
        bytes32 orgId,
        string calldata name
    ) external onlyAdmin {
        if (orgId == bytes32(0) || bytes(name).length == 0) {
            revert InvalidInput("orgId and name are required");
        }
        if (organizations[orgId].registeredAt != 0) {
            revert OrganizationAlreadyExists(orgId);
        }
        organizations[orgId] = Organization({
            orgId: orgId,
            name: name,
            active: true,
            registeredAt: block.timestamp
        });
        emit OrganizationRegistered(orgId, name, block.timestamp);
    }

    function setOrganizationActive(
        bytes32 orgId,
        bool active
    ) external onlyAdmin {
        if (organizations[orgId].registeredAt == 0) {
            revert OrganizationNotActive(orgId);
        }
        organizations[orgId].active = active;
        emit OrganizationStatusChanged(orgId, active, block.timestamp);
    }

    function authorizeDoctor(
        address doctor,
        bytes32 orgId
    ) external onlyAdmin {
        if (doctor == address(0)) {
            revert InvalidInput("doctor address cannot be zero");
        }
        if (!organizations[orgId].active) {
            revert OrganizationNotActive(orgId);
        }
        doctors[doctor] = DoctorAuth({
            authorized: true,
            orgId: orgId,
            updatedAt: block.timestamp
        });
        emit DoctorAuthorized(doctor, orgId, block.timestamp);
    }

    function revokeDoctor(address doctor) external onlyAdmin {
        if (doctor == address(0)) {
            revert InvalidInput("doctor address cannot be zero");
        }
        bytes32 orgId = doctors[doctor].orgId;
        doctors[doctor].authorized = false;
        doctors[doctor].updatedAt = block.timestamp;
        emit DoctorRevoked(doctor, orgId, block.timestamp);
    }

    function storeMedicalRecord(
        bytes32 recordId,
        bytes32 patientPseudoIdHash,
        bytes32 recordHash,
        bytes32 modelVersionHash
    ) external onlyAuthorizedDoctor {
        if (
            recordId == bytes32(0) ||
            patientPseudoIdHash == bytes32(0) ||
            recordHash == bytes32(0) ||
            modelVersionHash == bytes32(0)
        ) {
            revert InvalidInput("all hashes and identifiers must be non-zero");
        }
        if (records[recordId].exists) {
            revert RecordAlreadyExists(recordId);
        }

        bytes32 orgId = doctors[msg.sender].orgId;
        records[recordId] = RecordMetadata({
            recordId: recordId,
            patientPseudoIdHash: patientPseudoIdHash,
            recordHash: recordHash,
            modelVersionHash: modelVersionHash,
            orgId: orgId,
            submittedBy: msg.sender,
            timestamp: block.timestamp,
            exists: true
        });
        patientRecordIndex[patientPseudoIdHash].push(recordId);
        allRecordIds.push(recordId);

        emit MedicalRecordStored(
            recordId,
            patientPseudoIdHash,
            recordHash,
            modelVersionHash,
            orgId,
            msg.sender,
            block.timestamp
        );
    }

    /**
     * @notice Read-only integrity verification for a stored medical record.
     */
    function verifyMedicalRecord(
        bytes32 recordId,
        bytes32 expectedRecordHash
    )
        external
        view
        returns (bool valid, bytes32 storedHash, uint256 timestamp, address submittedBy)
    {
        RecordMetadata memory rec = records[recordId];
        if (!rec.exists) {
            revert RecordNotFound(recordId);
        }
        bool isMatch = (rec.recordHash == expectedRecordHash &&
            expectedRecordHash != bytes32(0));
        return (isMatch, rec.recordHash, rec.timestamp, rec.submittedBy);
    }

    /**
     * @notice Auditable verification transaction that emits a verification event on-chain.
     */
    function recordVerificationAudit(
        bytes32 recordId,
        bytes32 providedHash
    ) external returns (bool) {
        RecordMetadata memory rec = records[recordId];
        if (!rec.exists) {
            revert RecordNotFound(recordId);
        }
        bool isMatch = (rec.recordHash == providedHash && providedHash != bytes32(0));
        emit MedicalRecordVerified(
            recordId,
            providedHash,
            isMatch,
            msg.sender,
            block.timestamp
        );
        return isMatch;
    }

    function getRecordMetadata(
        bytes32 recordId
    ) external view returns (RecordMetadata memory) {
        if (!records[recordId].exists) {
            revert RecordNotFound(recordId);
        }
        return records[recordId];
    }

    function getOrganization(
        bytes32 orgId
    ) external view returns (Organization memory) {
        return organizations[orgId];
    }

    function isDoctorAuthorized(
        address doctor
    ) external view returns (bool authorized, bytes32 orgId) {
        DoctorAuth memory auth = doctors[doctor];
        return (auth.authorized && organizations[auth.orgId].active, auth.orgId);
    }

    function getPatientRecordIds(
        bytes32 patientPseudoIdHash
    ) external view returns (bytes32[] memory) {
        return patientRecordIndex[patientPseudoIdHash];
    }

    function getRecordCount() external view returns (uint256) {
        return allRecordIds.length;
    }
}
