# User Guide — MedChain AI-EHR

## Demo Accounts (Local Development)
- **Doctor**: `doctor@medchain.org` / `Doctor123!`
- **Admin**: `admin@medchain.org` / `Admin123!`
- **Patient**: `patient@medchain.org` / `Patient123!`

## Step-by-Step Clinical Screening Workflow
1. **Sign In**: Open `http://localhost:5173/login` and sign in as Doctor (or click **Doctor Demo**).
2. **Create or Select Synthetic Patient**: Navigate to **Patients → Add Synthetic Patient** to register a new synthetic case with an auto-generated `PAT-SYNTH-...` ID.
3. **Upload Chest X-Ray**: Go to **Upload Scan**, choose the patient and a PNG/JPG/JPEG chest X-ray, and upload.
4. **Run AI Screening & Grad-CAM**: On **AI Analysis**, select `efficientnet_b0` or `resnet50` and click **Run Deep Learning Analysis**. Inspect the prediction, confidence score, and three Grad-CAM visualizations (Original, Heatmap, Overlay).
5. **Clinician Review & Blockchain Anchor**: Review the explanation, choose Confirm/Override/Follow-up, enter clinical notes, keep **Anchor canonical SHA-256 record hash** checked, and click **Confirm Review & Save EHR Record**.
6. **Verify Integrity & Export PDF**: Open **Verify Integrity** to compare off-chain SHA-256 vs on-chain smart contract hash, or open the **Diagnostic Report** to download a structured PDF report.
7. **Admin Governance**: Sign in as Admin to manage users/roles (**User Management**) and inspect the **Audit Logs**.
