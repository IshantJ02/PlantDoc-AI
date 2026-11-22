// PlantDoc AI — Admin Users Page

import { useEffect, useState } from 'react';
import { adminApi } from '../../lib/api';
import { formatDate } from '../../lib/utils';

interface AdminUser {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  diagnosis_count: number;
  created_at: string;
}

export default function AdminUsers() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi.users().then(setUsers).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const toggleUser = async (userId: string, isActive: boolean) => {
    try {
      if (isActive) {
        await adminApi.deactivateUser(userId);
      } else {
        await adminApi.activateUser(userId);
      }
      setUsers(prev => prev.map(u =>
        u.id === userId ? { ...u, is_active: !isActive } : u
      ));
    } catch { /* ignore */ }
  };

  if (loading) return <div className="p-8 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading...</div>;

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">Admin / Users</p>
      <h1 className="heading-editorial text-3xl mb-6">User management</h1>

      <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-[var(--color-bg-secondary)] text-left">
              <th className="px-4 py-2.5 label-technical text-[10px]">Username</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Email</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Role</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Diagnoses</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Status</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Joined</th>
              <th className="px-4 py-2.5 label-technical text-[10px]">Action</th>
            </tr>
          </thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id} className="border-t border-[var(--color-border)]">
                <td className="px-4 py-3 font-medium">{u.username}</td>
                <td className="px-4 py-3 text-[var(--color-text-secondary)]">{u.email}</td>
                <td className="px-4 py-3">
                  <span className="font-mono text-xs">{u.role}</span>
                </td>
                <td className="px-4 py-3 font-mono text-xs">{u.diagnosis_count}</td>
                <td className="px-4 py-3">
                  <span className={`text-xs font-medium ${u.is_active ? 'text-[var(--color-botanical)]' : 'text-[var(--color-rust)]'}`}>
                    {u.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs text-[var(--color-text-tertiary)]">{formatDate(u.created_at)}</td>
                <td className="px-4 py-3">
                  {u.role !== 'admin' && (
                    <button
                      onClick={() => toggleUser(u.id, u.is_active)}
                      className="text-xs text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] underline"
                    >
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
