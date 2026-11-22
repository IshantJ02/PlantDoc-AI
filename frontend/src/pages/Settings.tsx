// PlantDoc AI — Settings Page

import { useAuth } from '../features/auth/AuthProvider';

export default function Settings() {
  const { user } = useAuth();

  return (
    <div className="p-8 max-w-3xl">
      <p className="label-technical mb-2">Settings</p>
      <h1 className="heading-editorial text-3xl mb-8">Account</h1>

      <div className="space-y-6">
        <div className="surface p-5">
          <p className="label-technical text-[10px] mb-4">Profile</p>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[var(--color-text-tertiary)]">Full name</p>
                <p className="text-sm">{user?.full_name || '—'}</p>
              </div>
            </div>
            <hr className="divider" />
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[var(--color-text-tertiary)]">Username</p>
                <p className="text-sm font-mono">{user?.username}</p>
              </div>
            </div>
            <hr className="divider" />
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[var(--color-text-tertiary)]">Email</p>
                <p className="text-sm">{user?.email}</p>
              </div>
            </div>
            <hr className="divider" />
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-[var(--color-text-tertiary)]">Role</p>
                <p className="text-sm font-mono">{user?.role}</p>
              </div>
            </div>
          </div>
        </div>

        <div className="surface p-5">
          <p className="label-technical text-[10px] mb-4">System</p>
          <div className="space-y-3 text-sm text-[var(--color-text-secondary)]">
            <p>PlantDoc AI v1.0.0</p>
            <p className="text-xs text-[var(--color-text-tertiary)]">
              Intelligent Computer Vision-Based Plant Disease Diagnosis and Decision Support System
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
