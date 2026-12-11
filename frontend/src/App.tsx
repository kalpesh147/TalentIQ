import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import RoleHome from "./pages/RoleHome";
import ProfilePage from "./pages/ProfilePage";
import CandidateDetailPage from "./pages/CandidateDetailPage";
import JobsPage from "./pages/JobsPage";
import JobFormPage from "./pages/JobFormPage";
import JobMatchesPage from "./pages/JobMatchesPage";
import CandidateJobsPage from "./pages/CandidateJobsPage";
import CandidateJobDetailPage from "./pages/CandidateJobDetailPage";
import MyApplicationsPage from "./pages/MyApplicationsPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import IntegrityPage from "./pages/IntegrityPage";
import VerifyPage from "./pages/VerifyPage";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./components/DashboardLayout";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<RoleHome />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/candidates/:id" element={<CandidateDetailPage />} />
            <Route path="/my-jobs" element={<CandidateJobsPage />} />
            <Route path="/my-jobs/:id" element={<CandidateJobDetailPage />} />
            <Route path="/my-applications" element={<MyApplicationsPage />} />
            <Route path="/verify" element={<VerifyPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/integrity" element={<IntegrityPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/new" element={<JobFormPage />} />
            <Route path="/jobs/:id" element={<JobMatchesPage />} />
            <Route path="/jobs/:id/edit" element={<JobFormPage />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}