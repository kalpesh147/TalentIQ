import { useAuthStore } from "../store/authStore";
import DashboardPage from "./DashboardPage";
import RecruiterDashboardPage from "./RecruiterDashboardPage";

export default function RoleHome() {
  const role = useAuthStore((s) => s.user?.role);
  return role === "candidate" ? <DashboardPage /> : <RecruiterDashboardPage />;
}