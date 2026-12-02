import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { DashboardPage } from "./pages/DashboardPage";
import { PatientsPage } from "./pages/PatientsPage";
import { AddPatientPage } from "./pages/AddPatientPage";
import { PatientDetailsPage } from "./pages/PatientDetailsPage";
import { UploadImagePage } from "./pages/UploadImagePage";
import { AIAnalysisPage } from "./pages/AIAnalysisPage";
import { ExplainabilityPage } from "./pages/ExplainabilityPage";
import { DiagnosisReportPage } from "./pages/DiagnosisReportPage";
import { RecordsPage } from "./pages/RecordsPage";
import { BlockchainVerifyPage } from "./pages/BlockchainVerifyPage";
import { TransactionHistoryPage } from "./pages/TransactionHistoryPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ProfilePage } from "./pages/ProfilePage";

const ProtectedRoute: React.FC<{
  children: React.ReactNode;
  roles?: Array<"ADMIN" | "DOCTOR" | "PATIENT">;
}> = ({ children, roles }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">
        Loading session...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return <DashboardLayout>{children}</DashboardLayout>;
};

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />

    <Route
      path="/"
      element={
        <ProtectedRoute>
          <DashboardPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/patients"
      element={
        <ProtectedRoute>
          <PatientsPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/patients/new"
      element={
        <ProtectedRoute roles={["ADMIN", "DOCTOR"]}>
          <AddPatientPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/patients/:id"
      element={
        <ProtectedRoute>
          <PatientDetailsPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/upload"
      element={
        <ProtectedRoute roles={["ADMIN", "DOCTOR"]}>
          <UploadImagePage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/analysis"
      element={
        <ProtectedRoute roles={["ADMIN", "DOCTOR"]}>
          <AIAnalysisPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/analysis/:id/explainability"
      element={
        <ProtectedRoute>
          <ExplainabilityPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/records"
      element={
        <ProtectedRoute>
          <RecordsPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/records/:id/report"
      element={
        <ProtectedRoute>
          <DiagnosisReportPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/blockchain/verify"
      element={
        <ProtectedRoute>
          <BlockchainVerifyPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/blockchain/transactions"
      element={
        <ProtectedRoute>
          <TransactionHistoryPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/users"
      element={
        <ProtectedRoute roles={["ADMIN"]}>
          <UserManagementPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/audit-logs"
      element={
        <ProtectedRoute roles={["ADMIN"]}>
          <AuditLogsPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/settings"
      element={
        <ProtectedRoute>
          <SettingsPage />
        </ProtectedRoute>
      }
    />
    <Route
      path="/profile"
      element={
        <ProtectedRoute>
          <ProfilePage />
        </ProtectedRoute>
      }
    />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
);

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
