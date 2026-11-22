// PlantDoc AI — Register Page

import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../features/auth/AuthProvider';
import { Leaf } from 'lucide-react';

export default function Register() {
  const [form, setForm] = useState({ email: '', username: '', password: '', fullName: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const update = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(prev => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    setLoading(true);
    try {
      await register(form.email, form.username, form.password, form.fullName || undefined);
      navigate('/app');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--color-bg-primary)] flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-6">
            <Leaf size={20} className="text-[var(--color-botanical)]" strokeWidth={1.5} />
            <span className="font-display text-xl font-semibold">PlantDoc AI</span>
          </Link>
          <h1 className="heading-editorial text-2xl mb-2">Create your account</h1>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Begin diagnosing plant health with computer vision.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 text-sm text-[var(--color-rust)] bg-[var(--color-rust-light)] border border-[var(--color-rust)]/20 rounded-md">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="fullName" className="block text-sm font-medium text-[var(--color-text-primary)] mb-1.5">Full name</label>
            <input id="fullName" type="text" value={form.fullName} onChange={update('fullName')} placeholder="Optional" autoComplete="name" />
          </div>

          <div>
            <label htmlFor="email" className="block text-sm font-medium text-[var(--color-text-primary)] mb-1.5">Email</label>
            <input id="email" type="email" value={form.email} onChange={update('email')} placeholder="you@example.com" required autoComplete="email" />
          </div>

          <div>
            <label htmlFor="username" className="block text-sm font-medium text-[var(--color-text-primary)] mb-1.5">Username</label>
            <input id="username" type="text" value={form.username} onChange={update('username')} placeholder="Choose a username" required autoComplete="username" />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-[var(--color-text-primary)] mb-1.5">Password</label>
            <input id="password" type="password" value={form.password} onChange={update('password')} placeholder="Minimum 8 characters" required autoComplete="new-password" />
          </div>

          <button type="submit" disabled={loading} className="btn btn-primary w-full">
            {loading ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <div className="mt-6 text-center">
          <p className="text-sm text-[var(--color-text-secondary)]">
            Already have an account?{' '}
            <Link to="/login" className="text-[var(--color-botanical)] hover:underline">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
