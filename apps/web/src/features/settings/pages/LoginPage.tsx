import { useState, useEffect } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { AlertCircle, CheckCircle2, Eye, EyeOff, Lock, Mail, RefreshCw, ScrollText } from 'lucide-react';
import { useAuth, DEMO_EMAIL, DEMO_PASSWORD } from '@/lib/auth';
import { api, API_BASE_URL } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Field, Input } from '@/components/ui/input';
import { DisclaimerBanner } from '@/components/common/states';

export const loginSchema = z.object({
  email: z.string().trim().min(1, 'Email is required').email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { login } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [isCheckingServer, setIsCheckingServer] = useState(false);
  const [serverOnline, setServerOnline] = useState<boolean | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  });

  const checkServer = async () => {
    setIsCheckingServer(true);
    const ok = await api.checkConnection();
    setServerOnline(ok);
    setIsCheckingServer(false);
    if (ok && serverError && serverError.includes('Cannot connect')) {
      setServerError(null);
    }
  };

  useEffect(() => {
    void checkServer();
  }, []);

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login(values.email, values.password);
    } catch (error) {
      setServerError(error instanceof Error ? error.message : 'Unable to sign in. Please try again.');
      void checkServer();
    }
  };

  const fillDemo = () => {
    setValue('email', DEMO_EMAIL, { shouldValidate: true });
    setValue('password', DEMO_PASSWORD, { shouldValidate: true });
    setServerError(null);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12 dark:bg-slate-950">
      <div className="w-full max-w-md space-y-5">
        <div className="flex items-center justify-center gap-3">
          <div className="rounded-lg bg-brand-600 p-2 text-white">
            <ScrollText className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900 dark:text-white">ReguLens AI</h1>
            <p className="text-xs text-slate-500">Regulatory Change & Compliance Copilot</p>
          </div>
        </div>
        <Card>
          <CardContent className="p-6">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Sign in</h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Access your compliance workspace.</p>

            <div className="mt-3 flex items-center justify-between rounded-md bg-slate-100 px-3 py-1.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              <span className="flex items-center gap-1.5">
                <span
                  className={`inline-block h-2 w-2 rounded-full ${
                    serverOnline === true
                      ? 'bg-emerald-500 shadow-sm shadow-emerald-500/50'
                      : serverOnline === false
                      ? 'bg-amber-500 animate-pulse'
                      : 'bg-slate-400'
                  }`}
                />
                Backend API: {serverOnline === true ? 'Connected' : serverOnline === false ? 'Booting / Connecting...' : 'Checking...'}
              </span>
              <button
                type="button"
                onClick={checkServer}
                disabled={isCheckingServer}
                className="flex items-center gap-1 text-[11px] font-medium text-brand-600 hover:underline dark:text-brand-400"
              >
                <RefreshCw className={`h-3 w-3 ${isCheckingServer ? 'animate-spin' : ''}`} />
                Test
              </button>
            </div>

            {serverError && (
              <div
                className="mt-4 flex flex-col gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300"
                role="alert"
              >
                <div className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{serverError}</span>
                </div>
                {serverError.includes('Cannot connect') && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="self-start mt-1 border-red-300 text-red-700 hover:bg-red-100"
                    onClick={checkServer}
                    loading={isCheckingServer}
                  >
                    Retry Connection
                  </Button>
                )}
              </div>
            )}

            <form className="mt-5 space-y-4" onSubmit={handleSubmit(onSubmit)} noValidate>
              <Field label="Email address" htmlFor="email" error={errors.email?.message}>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <Input
                    id="email"
                    type="email"
                    autoComplete="email"
                    className="pl-9"
                    placeholder="you@company.com"
                    aria-invalid={Boolean(errors.email)}
                    {...register('email')}
                  />
                </div>
              </Field>
              <Field label="Password" htmlFor="password" error={errors.password?.message}>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <Input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    className="px-9"
                    placeholder="••••••••"
                    aria-invalid={Boolean(errors.password)}
                    {...register('password')}
                  />
                  <button
                    type="button"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-2 top-2 rounded p-1 text-slate-400 hover:text-slate-700"
                    onClick={() => setShowPassword((current) => !current)}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </Field>
              <Button type="submit" className="w-full" loading={isSubmitting}>
                Sign in
              </Button>
            </form>

            <div className="mt-5 rounded-md border border-dashed border-slate-300 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/50">
              <p className="text-xs font-semibold text-slate-600 dark:text-slate-300">Demo credentials</p>
              <p className="mt-1 font-mono text-[11px] text-slate-500 dark:text-slate-400">
                {DEMO_EMAIL} / {DEMO_PASSWORD}
              </p>
              <Button type="button" variant="ghost" size="sm" className="mt-2 px-0" onClick={fillDemo}>
                Use demo credentials
              </Button>
            </div>
          </CardContent>
        </Card>
        <DisclaimerBanner>
          Synthetic compliance data for demonstration only. AI-generated analysis requires human review and is not legal
          advice.
        </DisclaimerBanner>
      </div>
    </div>
  );
}
