import { ethers } from "hardhat";
import * as fs from "fs";
import * as path from "path";

async function main() {
  const [deployer, doctorSigner] = await ethers.getSigners();
  console.log("Deploying MedicalRecords contract with account:", deployer.address);

  const MedicalRecords = await ethers.getContractFactory("MedicalRecords");
  const contract = await MedicalRecords.deploy();
  await contract.waitForDeployment();

  const contractAddress = await contract.getAddress();
  console.log("MedicalRecords deployed to:", contractAddress);

  // Register default demonstration hospital organization
  const defaultOrgString =
    process.env.BLOCKCHAIN_DEFAULT_ORG_ID || "ORG-METRO-GENERAL-01";
  const orgId = ethers.keccak256(ethers.toUtf8Bytes(defaultOrgString));

  const regTx = await contract.registerOrganization(
    orgId,
    "Metro General Academic Medical Center"
  );
  await regTx.wait();
  console.log("Registered default organization:", defaultOrgString, orgId);

  // Authorize deployer and second account as authorized clinician signers for local dev
  const authTx1 = await contract.authorizeDoctor(deployer.address, orgId);
  await authTx1.wait();
  console.log("Authorized deployer signer:", deployer.address);

  if (doctorSigner) {
    const authTx2 = await contract.authorizeDoctor(doctorSigner.address, orgId);
    await authTx2.wait();
    console.log("Authorized secondary clinician signer:", doctorSigner.address);
  }

  // Persist deployment metadata & ABI for backend Web3 integration
  const artifactPath = path.join(
    __dirname,
    "../artifacts/contracts/MedicalRecords.sol/MedicalRecords.json"
  );
  const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
  const deploymentOut = {
    contractName: "MedicalRecords",
    address: contractAddress,
    chainId: Number((await ethers.provider.getNetwork()).chainId),
    deployer: deployer.address,
    defaultOrgString,
    defaultOrgId: orgId,
    deployedAt: new Date().toISOString(),
    abi: artifact.abi,
  };

  const outFile = path.join(__dirname, "../deployment.json");
  fs.writeFileSync(outFile, JSON.stringify(deploymentOut, null, 2));
  console.log("Saved deployment metadata to:", outFile);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
