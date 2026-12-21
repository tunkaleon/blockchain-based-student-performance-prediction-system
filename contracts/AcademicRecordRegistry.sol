// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title Academic Record Registry
/// @notice Stores only references and hashes of academic prediction records (no personal data).
contract AcademicRecordRegistry {
    address public admin;
    mapping(address => bool) public isLecturer;

    struct Record {
        bytes32 studentRef;       // random pseudonymous student reference
        bytes32 recordHash;       // SHA-256 or Keccak-256 of (salt + record)
        bytes32 previousRecordId; // 0x0 for a first version
        uint256 version;
        uint256 timestamp;
        address registeredBy;
        bool exists;
    }

    mapping(bytes32 => bool) public studentExists;
    mapping(bytes32 => Record) private records;                 // recordId => record
    mapping(bytes32 => bytes32[]) private recordsOfStudent;     // studentRef => recordIds

    event LecturerAuthorised(address indexed lecturer);
    event LecturerRevoked(address indexed lecturer);
    event StudentRegistered(bytes32 indexed studentRef, address indexed by);
    event RecordRegistered(bytes32 indexed recordId, bytes32 indexed studentRef,
                           bytes32 recordHash, uint256 version, uint256 timestamp, address indexed by);

    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin");
        _;
    }

    modifier onlyAuthorised() {
        require(msg.sender == admin || isLecturer[msg.sender], "Not authorised");
        _;
    }

    constructor() {
        admin = msg.sender;
    }

    // ---------- access control ----------
    function authoriseLecturer(address lecturer) external onlyAdmin {
        require(lecturer != address(0), "Zero address");
        isLecturer[lecturer] = true;
        emit LecturerAuthorised(lecturer);
    }

    function revokeLecturer(address lecturer) external onlyAdmin {
        isLecturer[lecturer] = false;
        emit LecturerRevoked(lecturer);
    }

    // ---------- registration ----------
    function registerStudent(bytes32 studentRef) external onlyAuthorised {
        require(studentRef != bytes32(0), "Empty reference");
        require(!studentExists[studentRef], "Student already registered");
        studentExists[studentRef] = true;
        emit StudentRegistered(studentRef, msg.sender);
    }

    /// @notice Register a new record (version 1).
    function registerRecord(bytes32 recordId, bytes32 studentRef, bytes32 recordHash)
        external onlyAuthorised
    {
        _store(recordId, studentRef, recordHash, bytes32(0), 1);
    }

    /// @notice Register a correction as a NEW version; the old record is never overwritten.
    function registerCorrection(bytes32 newRecordId, bytes32 previousRecordId, bytes32 newHash)
        external onlyAuthorised
    {
        Record storage previous = records[previousRecordId];
        require(previous.exists, "Previous record not found");
        _store(newRecordId, previous.studentRef, newHash, previousRecordId, previous.version + 1);
    }

    function _store(bytes32 recordId, bytes32 studentRef, bytes32 recordHash,
                    bytes32 previousRecordId, uint256 version) private {
        require(studentExists[studentRef], "Unknown student");
        require(recordId != bytes32(0) && recordHash != bytes32(0), "Empty id or hash");
        require(!records[recordId].exists, "Record already exists");   // no overwriting
        records[recordId] = Record(studentRef, recordHash, previousRecordId, version,
                                   block.timestamp, msg.sender, true);
        recordsOfStudent[studentRef].push(recordId);
        emit RecordRegistered(recordId, studentRef, recordHash, version, block.timestamp, msg.sender);
    }

    // ---------- retrieval and verification ----------
    function getRecord(bytes32 recordId) external view returns (
        bytes32 studentRef, bytes32 recordHash, bytes32 previousRecordId,
        uint256 version, uint256 timestamp, address registeredBy)
    {
        Record storage r = records[recordId];
        require(r.exists, "Record not found");
        return (r.studentRef, r.recordHash, r.previousRecordId, r.version, r.timestamp, r.registeredBy);
    }

    function getStudentRecords(bytes32 studentRef) external view returns (bytes32[] memory) {
        return recordsOfStudent[studentRef];
    }

    function verifyRecord(bytes32 recordId, bytes32 recordHash) external view returns (bool) {
        Record storage r = records[recordId];
        return r.exists && r.recordHash == recordHash;
    }
}
