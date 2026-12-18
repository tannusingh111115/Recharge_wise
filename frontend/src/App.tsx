import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import {
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from "./pages/AuthPages";
import { BundleOptimiserPage } from "./pages/BundleOptimiserPage";
import { ComparePage } from "./pages/ComparePage";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";
import { NetworkPage } from "./pages/NetworkPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { PlanDetailPage } from "./pages/PlanDetailPage";
import { PlansExplorerPage } from "./pages/PlansExplorerPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import {
  FeedbackPage,
  PrivacyPage,
  SettingsPage,
  TermsPage,
} from "./pages/SettingsAndLegalPages";
import { SubscriptionsPage } from "./pages/SubscriptionsPage";

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Layout>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
              <Route path="/onboarding" element={<OnboardingPage />} />
              <Route path="/plans" element={<PlansExplorerPage />} />
              <Route path="/plans/:id" element={<PlanDetailPage />} />
              <Route path="/compare" element={<ComparePage />} />
              <Route path="/recommendations" element={<RecommendationsPage />} />
              <Route path="/optimiser" element={<BundleOptimiserPage />} />
              <Route path="/subscriptions" element={<SubscriptionsPage />} />
              <Route path="/network" element={<NetworkPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/admin" element={<AdminDashboardPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/privacy" element={<PrivacyPage />} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="/feedback" element={<FeedbackPage />} />
            </Routes>
          </Layout>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
