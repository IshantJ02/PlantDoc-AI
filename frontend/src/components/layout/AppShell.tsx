// PlantDoc AI — App Shell Layout with Mobile Navigation Drawer

import { useState } from 'react';
import { Outlet, NavLink, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../features/auth/AuthProvider';
import {
  LayoutDashboard, Plus, Clock, Activity, BookOpen,
  Settings, LogOut, Shield, Leaf, Layers, Cpu, Sparkles,
  Menu, X, ExternalLink
} from 'lucide-react';

const navItems = [
  { to: '/app', icon: LayoutDashboard, label: 'Command Center', end: true },
  { to: '/app/diagnose', icon: Plus, label: 'New Diagnosis' },
  { to: '/app/history', icon: Clock, label: 'Specimen Archive' },
  { to: '/app/timeline', icon: Activity, label: 'Plant Health' },
  { to: '/app/knowledge', icon: BookOpen, label: 'Knowledge Base' },
  { to: '/app/solutions', icon: Sparkles, label: 'Solutions Discovery' },
  { to: '/app/capabilities', icon: Layers, label: 'Capabilities' },
];

export default function AppShell() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const closeMobile = () => setMobileMenuOpen(false);

  const navigationContent = (
    <>
      {/* Logo */}
      <div className="px-5 py-5 border-b border-[var(--color-border)] flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <Leaf size={22} className="text-[var(--color-botanical)]" strokeWidth={1.75} />
          <div>
            <h1 className="font-display text-lg font-semibold leading-tight text-[var(--color-text-primary)]">
              PlantDoc AI
            </h1>
            <span className="label-technical text-[9px] text-[var(--color-botanical)]">Botanical Intelligence</span>
          </div>
        </Link>
        {mobileMenuOpen && (
          <button onClick={closeMobile} className="md:hidden text-[var(--color-text-tertiary)] hover:text-black">
            <X size={20} />
          </button>
        )}
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 py-3 px-3 space-y-0.5 overflow-y-auto">
        <p className="px-3 text-[10px] label-technical text-[var(--color-text-tertiary)] mb-1">Navigation</p>
        {navItems.map(({ to, icon: Icon, label, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={closeMobile}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                isActive
                  ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium border-l-2 border-[var(--color-botanical)]'
                  : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]/50'
              }`
            }
          >
            <Icon size={16} strokeWidth={1.5} />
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
              onClick={closeMobile}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium'
                    : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]/50'
                }`
              }
            >
              <Shield size={16} strokeWidth={1.5} />
              Admin Command
            </NavLink>
            <NavLink
              to="/app/admin/observatory"
              onClick={closeMobile}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? 'bg-[var(--color-bg-secondary)] text-[var(--color-text-primary)] font-medium'
                    : 'text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]/50'
                }`
              }
            >
              <Cpu size={16} strokeWidth={1.5} />
              Model Observatory
            </NavLink>
          </>
        )}

        <hr className="divider my-3" />
        <Link
          to="/"
          className="flex items-center gap-2.5 px-3 py-2 rounded-md text-xs text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-bg-secondary)]/50 transition-colors"
        >
          <ExternalLink size={14} />
          <span>Exhibition Experience</span>
        </Link>
      </nav>

      {/* User section */}
      <div className="border-t border-[var(--color-border)] px-3 py-3 bg-[var(--color-bg-surface)]">
        <div className="flex items-center gap-3 px-3 py-2">
          <div className="w-8 h-8 rounded-full bg-[var(--color-botanical-light)] flex items-center justify-center text-xs font-semibold text-[var(--color-botanical)]">
            {user?.username?.charAt(0).toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-semibold text-[var(--color-text-primary)] truncate">
              {user?.username}
            </p>
            <p className="text-[10px] text-[var(--color-text-tertiary)] truncate font-mono">
              {user?.role?.toUpperCase()}
            </p>
          </div>
        </div>
        <div className="flex gap-1 mt-1">
          <NavLink
            to="/app/settings"
            onClick={closeMobile}
            className="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-secondary)] flex-1"
          >
            <Settings size={13} strokeWidth={1.5} />
            <span>Settings</span>
          </NavLink>
          <button
            onClick={handleLogout}
            className="flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-secondary)] flex-1"
          >
            <LogOut size={13} strokeWidth={1.5} />
            <span>Logout</span>
          </button>
        </div>
      </div>
    </>
  );

  return (
    <div className="flex h-screen bg-[var(--color-bg-primary)] overflow-hidden">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex w-64 flex-col border-r border-[var(--color-border)] bg-[var(--color-bg-surface)] shrink-0">
        {navigationContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden bg-black/50">
          <div className="w-72 bg-[var(--color-bg-surface)] flex flex-col h-full shadow-2xl animate-fade-in">
            {navigationContent}
          </div>
          <div className="flex-1" onClick={closeMobile} />
        </div>
      )}

      {/* Main Container */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Mobile Top Header */}
        <header className="md:hidden flex items-center justify-between px-4 py-3 bg-[var(--color-bg-surface)] border-b border-[var(--color-border)] shrink-0">
          <button
            onClick={() => setMobileMenuOpen(true)}
            className="p-1.5 text-[var(--color-text-secondary)] hover:text-black"
          >
            <Menu size={20} />
          </button>

          <Link to="/" className="flex items-center gap-2">
            <Leaf size={18} className="text-[var(--color-botanical)]" />
            <span className="font-display font-semibold text-base text-[var(--color-text-primary)]">
              PlantDoc
            </span>
          </Link>

          <Link to="/app/diagnose" className="btn btn-botanical btn-sm !p-1.5 !px-2.5 text-xs">
            <Plus size={14} />
          </Link>
        </header>

        {/* Content Viewport */}
        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

