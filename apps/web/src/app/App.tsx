import { Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { ProtectedRoute } from '@/components/layout/ProtectedRoute';
import { DashboardPage } from '@/features/dashboard/pages/DashboardPage';
import { RegulationsPage } from '@/features/regulations/pages/RegulationsPage';
import { ObligationsPage } from '@/features/obligations/pages/ObligationsPage';
import { PoliciesPage } from '@/features/policies/pages/PoliciesPage';
import { ControlsPage } from '@/features/controls/pages/ControlsPage';
import { FindingsPage } from '@/features/findings/pages/FindingsPage';
import { ActionPlansPage } from '@/features/action-plans/pages/ActionPlansPage';
import { ReviewPage } from '@/features/review/pages/ReviewPage';
import { AuditPage } from '@/features/audit/pages/AuditPage';
import { SettingsPage } from '@/features/settings/pages/SettingsPage';
import { ProfilePage } from '@/features/settings/pages/ProfilePage';
import { LoginPage } from '@/features/settings/pages/LoginPage';

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route path="/regulations" element={<RegulationsPage />} />
        <Route path="/obligations" element={<ObligationsPage />} />
        <Route path="/policies" element={<PoliciesPage />} />
        <Route path="/controls" element={<ControlsPage />} />
        <Route path="/findings" element={<FindingsPage />} />
        <Route path="/action-plans" element={<ActionPlansPage />} />
        <Route path="/review" element={<ReviewPage />} />
        <Route path="/audit" element={<AuditPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
