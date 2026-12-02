import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";
import { AddPatientPage } from "../pages/AddPatientPage";
import { StatusBadge } from "../components/StatusBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { ThemeProvider } from "../context/ThemeContext";
import { AuthProvider } from "../context/AuthContext";
import { authApi, patientsApi } from "../services/api";

vi.mock("../services/api", () => ({
  authApi: {
    login: vi.fn().mockResolvedValue({
      access_token: "test-access",
      refresh_token: "test-refresh",
      token_type: "bearer",
      expires_in_minutes: 30,
      user: {
        id: "u1",
        email: "doctor@medchain.org",
        full_name: "Dr. Test",
        role: "DOCTOR",
        is_active: true,
        created_at: new Date().toISOString(),
      },
    }),
    register: vi.fn(),
    me: vi.fn().mockRejectedValue(new Error("unauthenticated")),
    logout: vi.fn(),
    updateMe: vi.fn(),
  },
  patientsApi: {
    create: vi.fn().mockResolvedValue({
      id: "p1",
      pseudo_id: "PAT-SYNTH-1234",
      full_name: "Synthetic Patient",
      sex: "Female",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }),
  },
}));

describe("MedChain Frontend Components, Forms & Auth Flows", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders clinical disclaimer notice clearly", () => {
    render(<DisclaimerBanner />);
    expect(screen.getByText(/Academic Research Prototype Notice/i)).toBeInTheDocument();
    expect(screen.getByText(/not clinically validated medical diagnoses/i)).toBeInTheDocument();
  });

  it("renders status badges with formatted labels", () => {
    render(<StatusBadge status="VERIFIED" />);
    expect(screen.getByText("VERIFIED")).toBeInTheDocument();

    render(<StatusBadge status="NOT_SUBMITTED" />);
    expect(screen.getByText("NOT SUBMITTED")).toBeInTheDocument();
  });

  it("renders LoginPage, supports quick-fill demo credentials, and submits login", async () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    );

    fireEvent.click(screen.getByRole("button", { name: "Doctor Demo" }));
    const emailInput = screen.getByPlaceholderText("doctor@medchain.org") as HTMLInputElement;
    expect(emailInput.value).toBe("doctor@medchain.org");

    fireEvent.click(screen.getByRole("button", { name: "Sign In" }));
    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith("doctor@medchain.org", "Doctor123!");
    });
  });

  it("validates short passwords on RegisterPage", async () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter>
            <RegisterPage />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    );

    fireEvent.change(screen.getByPlaceholderText("Dr. Jordan Patel"), {
      target: { value: "Dr. Test User" },
    });
    fireEvent.change(screen.getByPlaceholderText("clinician@hospital.local"), {
      target: { value: "test@medchain.local" },
    });
    fireEvent.change(screen.getByPlaceholderText("Minimum 8 characters"), {
      target: { value: "short" },
    });
    fireEvent.submit(screen.getByRole("button", { name: "Register" }).closest("form")!);

    expect(
      await screen.findByText(/Password must be at least 8 characters long/i)
    ).toBeInTheDocument();
  });

  it("submits synthetic patient creation on AddPatientPage", async () => {
    render(
      <MemoryRouter>
        <AddPatientPage />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText("Jordan Taylor (Synthetic)"), {
      target: { value: "Synthetic Patient" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create Patient" }));

    await waitFor(() => {
      expect(patientsApi.create).toHaveBeenCalled();
    });
  });
});
