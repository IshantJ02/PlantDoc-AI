// PlantDoc AI — App Shell Layout

import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../features/auth/AuthProvider';
import {
  LayoutDashboard, Plus, Clock, Activity, BookOpen,
  Settings, LogOut, Shield, Leaf, Layers, Cpu, Sparkles,
} from 'lucide-react';

const navItems = [
  { to: '/app', icon: LayoutDashboard, label: 'Overview', end: true },
  { to: '/app/diagnose', icon: Plus, label: 'New Diagnosis' },
  { to: '/app/history', icon: Clock, label: 'History' },
  { to: '/app/timeline', icon: Activity, label: 'Timeline' },
  { to: '/app/knowledge', icon: BookOpen, label: 'Knowledge' },
  { to: '/app/solutions', icon: Sparkles, label: 'Solutions' },
  { to: '/app/capabilities', icon: Layers, label: 'Capabilities' },
];

export default function AppShell() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="flex h-screen bg-[var(--color-bg-primary)]">
      {/* Sidebar */}
      <aside className="w-60 flex flex-col border-r border-[var(--color-border)] bg-[var(--color-bg-surface)]">
        {/* Logo */}
        <div className="px-5 py-5 border-b border-[var(--color-border)]">
          <div className="flex items-center gap-2.5">
            <Leaf size={20} className="text-[var(--color-botanical)]" strokeWidth={1.5} />
            <div>
              <h1 className="font-display text-lg font-semibold leading-tight text-[var(--color-text-primary)]">
                PlantDoc
              </h1>
              <span className="label-technical text-[10px]">AI Diagnostics</span>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-3 px-3 space-y-0.5">
          {navItems.map(({ to, icon: Icon, label, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium'
                    : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]'
                }`
              }
            >
              <Icon size={17} strokeWidth={1.5} />
              {label}
            </NavLink>
          ))}

          {isAdmin && (
            <>
              <hr className="divider my-3" />
              <p className="px-3 text-[10px] label-technical text-[var(--color-text-tertiary)] mb-1">Administration</p>
              <NavLink
                to="/app/admin"
                end
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                    isActive
                      ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium'
                      : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]'
                  }`
                }
              >
                <Shield size={17} strokeWidth={1.5} />
                Admin
              </NavLink>
              <NavLink
                to="/app/admin/observatory"
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                    isActive
                      ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium'
                      : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]'
                  }`
                }
              >
                <Cpu size={17} strokeWidth={1.5} />
                Observatory
              </NavLink>
            </>
          )}
        </nav>

        {/* User section */}
        <div className="border-t border-[var(--color-border)] px-3 py-3">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="w-8 h-8 rounded-full bg-[var(--color-bg-secondary)] flex items-center justify-center text-sm font-medium text-[var(--color-text-secondary)]">
              {user?.username?.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-[var(--color-text-primary)] truncate">
                {user?.username}
              </p>
              <p className="text-xs text-[var(--color-text-tertiary)] truncate">
                {user?.email}
              </p>
            </div>
          </div>
          <div className="flex gap-1 mt-1">
            <NavLink
              to="/app/settings"
              className="flex items-center gap-2 px-3 py-1.5 rounded-md text-xs text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-secondary)] flex-1"
            >
              <Settings size={14} strokeWidth={1.5} />
              Settings
            </NavLink>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 px-3 py-1.5 rounded-md text-xs text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-secondary)] flex-1"
            >
              <LogOut size={14} strokeWidth={1.5} />
              Log out
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
