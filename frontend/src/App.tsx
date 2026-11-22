// PlantDoc AI — App Router

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './features/auth/AuthProvider';
import AppShell from './components/layout/AppShell';
import Landing from './pages/Landing';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import NewDiagnosis from './pages/NewDiagnosis';
import DiagnosisResult from './pages/DiagnosisResult';
import History from './pages/History';
import Timeline from './pages/Timeline';
import KnowledgeBase from './pages/KnowledgeBase';
import Capabilities from './pages/Capabilities';
import Solutions from './pages/Solutions';
import Settings from './pages/Settings';
import AdminOverview from './pages/admin/AdminOverview';
import AdminUsers from './pages/admin/AdminUsers';
import AdminFeedback from './pages/admin/AdminFeedback';
import ModelObservatory from './pages/admin/ModelObservatory';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isAdmin, isLoading } = useAuth();
  if (isLoading) return null;
  if (!isAdmin) return <Navigate to="/app" replace />;
  return <>{children}</>;
}

function PublicRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return null;
  if (isAuthenticated) return <Navigate to="/app" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
          <Route path="/register" element={<PublicRoute><Register /></PublicRoute>} />

          {/* App routes */}
          <Route path="/app" element={<ProtectedRoute><AppShell /></ProtectedRoute>}>
            <Route index element={<Dashboard />} />
            <Route path="diagnose" element={<NewDiagnosis />} />
            <Route path="diagnosis/:id" element={<DiagnosisResult />} />
            <Route path="history" element={<History />} />
            <Route path="timeline" element={<Timeline />} />
            <Route path="knowledge" element={<KnowledgeBase />} />
            <Route path="capabilities" element={<Capabilities />} />
            <Route path="solutions" element={<Solutions />} />
            <Route path="solutions/:diagnosisId" element={<Solutions />} />
            <Route path="settings" element={<Settings />} />

            {/* Admin */}
            <Route path="admin" element={<AdminRoute><AdminOverview /></AdminRoute>} />
            <Route path="admin/users" element={<AdminRoute><AdminUsers /></AdminRoute>} />
            <Route path="admin/feedback" element={<AdminRoute><AdminFeedback /></AdminRoute>} />
            <Route path="admin/observatory" element={<AdminRoute><ModelObservatory /></AdminRoute>} />
          </Route>

          {/* Catch-all */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

