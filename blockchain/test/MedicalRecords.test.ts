import { expect } from "chai";
import { ethers } from "hardhat";

describe("MedicalRecords Smart Contract", function () {
  async function deployFixture() {
    const [admin, doctor, unauthorized, secondDoctor] = await ethers.getSigners();
    const MedicalRecords = await ethers.getContractFactory("MedicalRecords");
    const contract = await MedicalRecords.deploy();
    await contract.waitForDeployment();

    const orgId = ethers.keccak256(ethers.toUtf8Bytes("ORG-METRO-GENERAL-01"));
    const recordId = ethers.keccak256(ethers.toUtf8Bytes("REC-0001"));
    const patientPseudoIdHash = ethers.keccak256(ethers.toUtf8Bytes("PAT-SYNTH-001"));
    const recordHash = ethers.sha256(ethers.toUtf8Bytes('{"diagnosis":"Pneumonia"}'));
    const modelVersionHash = ethers.sha256(ethers.toUtf8Bytes("efficientnet_b0_v1.0.0"));

    return {
      contract,
      admin,
      doctor,
      unauthorized,
      secondDoctor,
      orgId,
      recordId,
      patientPseudoIdHash,
      recordHash,
      modelVersionHash,
    };
  }

  it("registers an organization and authorizes a doctor", async function () {
    const { contract, doctor, orgId } = await deployFixture();
    await expect(contract.registerOrganization(orgId, "Metro General Hospital"))
      .to.emit(contract, "OrganizationRegistered");

    await expect(contract.authorizeDoctor(doctor.address, orgId))
      .to.emit(contract, "DoctorAuthorized");

    const [authorized, assignedOrg] = await contract.isDoctorAuthorized(doctor.address);
    expect(authorized).to.equal(true);
    expect(assignedOrg).to.equal(orgId);
  });

  it("blocks non-admin from registering organizations or authorizing doctors", async function () {
    const { contract, doctor, unauthorized, orgId } = await deployFixture();
    await expect(
      contract.connect(unauthorized).registerOrganization(orgId, "Rogue Org")
    ).to.be.revertedWithCustomError(contract, "UnauthorizedAdmin");

    await contract.registerOrganization(orgId, "Metro General Hospital");
    await expect(
      contract.connect(unauthorized).authorizeDoctor(doctor.address, orgId)
    ).to.be.revertedWithCustomError(contract, "UnauthorizedAdmin");
  });

  it("blocks unauthorized accounts from storing medical records", async function () {
    const { contract, unauthorized, recordId, patientPseudoIdHash, recordHash, modelVersionHash } =
      await deployFixture();

    await expect(
      contract
        .connect(unauthorized)
        .storeMedicalRecord(recordId, patientPseudoIdHash, recordHash, modelVersionHash)
    ).to.be.revertedWithCustomError(contract, "UnauthorizedDoctor");
  });

  it("stores a medical record hash and verifies integrity", async function () {
    const {
      contract,
      doctor,
      orgId,
      recordId,
      patientPseudoIdHash,
      recordHash,
      modelVersionHash,
    } = await deployFixture();

    await contract.registerOrganization(orgId, "Metro General Hospital");
    await contract.authorizeDoctor(doctor.address, orgId);

    await expect(
      contract
        .connect(doctor)
        .storeMedicalRecord(recordId, patientPseudoIdHash, recordHash, modelVersionHash)
    ).to.emit(contract, "MedicalRecordStored");

    const [valid, storedHash, timestamp, submittedBy] = await contract.verifyMedicalRecord(
      recordId,
      recordHash
    );
    expect(valid).to.equal(true);
    expect(storedHash).to.equal(recordHash);
    expect(timestamp).to.be.greaterThan(0);
    expect(submittedBy).to.equal(doctor.address);

    const tamperedHash = ethers.sha256(ethers.toUtf8Bytes('{"diagnosis":"Normal"}'));
    const [tamperedValid] = await contract.verifyMedicalRecord(recordId, tamperedHash);
    expect(tamperedValid).to.equal(false);

    const meta = await contract.getRecordMetadata(recordId);
    expect(meta.patientPseudoIdHash).to.equal(patientPseudoIdHash);
    expect(meta.orgId).to.equal(orgId);
    expect(await contract.getRecordCount()).to.equal(1n);
  });

  it("prevents overwriting an existing medical record and enforces revocation", async function () {
    const {
      contract,
      doctor,
      orgId,
      recordId,
      patientPseudoIdHash,
      recordHash,
      modelVersionHash,
    } = await deployFixture();

    await contract.registerOrganization(orgId, "Metro General Hospital");
    await contract.authorizeDoctor(doctor.address, orgId);

    await contract
      .connect(doctor)
      .storeMedicalRecord(recordId, patientPseudoIdHash, recordHash, modelVersionHash);

    await expect(
      contract
        .connect(doctor)
        .storeMedicalRecord(recordId, patientPseudoIdHash, recordHash, modelVersionHash)
    ).to.be.revertedWithCustomError(contract, "RecordAlreadyExists");

    await expect(contract.revokeDoctor(doctor.address))
      .to.emit(contract, "DoctorRevoked");

    const newRecordId = ethers.keccak256(ethers.toUtf8Bytes("REC-0002"));
    await expect(
      contract
        .connect(doctor)
        .storeMedicalRecord(newRecordId, patientPseudoIdHash, recordHash, modelVersionHash)
    ).to.be.revertedWithCustomError(contract, "UnauthorizedDoctor");
  });
});
