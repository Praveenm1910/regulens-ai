import { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { AlertCircle, CheckCircle2, KeyRound, Undo2 } from 'lucide-react';
import { AsyncContent, DisclaimerBanner } from '@/components/common/states';
import { PageHeader } from '@/components/common/PageHeader';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { DialogSection, KeyValue } from '@/components/ui/dialog';
import { Field, Input } from '@/components/ui/input';
import { TableSkeleton } from '@/components/ui/skeleton';
import { formatDateTime } from '@/lib/utils';
import { NotificationPanel } from '../components/Notifications';
import { ProfileFormFields } from '../components/ProfileFormFields';
import { useChangePassword, useProfile, useUpdateProfile } from '../hooks/useProfile';
import {
  changePasswordSchema,
  profileSchema,
  profileValuesFromUser,
  toProfileUpdate,
  type ChangePasswordFormValues,
  type ProfileFormValues,
} from '../lib/profileSchema';

function Banner({ message, error }: { message: string | null; error?: boolean }) {
  if (!message) return null;
  return (
    <div
      className={`mb-4 flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${error ? 'border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300' : 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300'}`}
      role={error ? 'alert' : 'status'}
      data-testid={error ? 'profile-error' : 'profile-success'}
    >
      {error ? <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" /> : <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />}
      <span>{message}</span>
    </div>
  );
}

function ChangePasswordCard() {
  const mutation = useChangePassword();
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const form = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: { current_password: '', new_password: '', confirm_password: '' },
  });

  useEffect(() => {
    if (message && !error) form.reset({ current_password: '', new_password: '', confirm_password: '' });
  }, [message, error, form]);

  const submit = form.handleSubmit(async (values) => {
    setMessage(null);
    setError(false);
    try {
      const result = await mutation.mutateAsync({
        current_password: values.current_password,
        new_password: values.new_password,
      });
      setMessage(result.message);
    } catch (cause) {
      setError(true);
      setMessage(cause instanceof Error ? cause.message : 'Unable to change the password.');
    }
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2"><KeyRound className="h-4 w-4" /> Change password</CardTitle>
        <CardDescription>Use a strong, unique password. Profile updates never include password fields.</CardDescription>
      </CardHeader>
      <CardContent>
        <Banner message={message} error={error} />
        <form className="max-w-md space-y-4" onSubmit={submit} noValidate>
          <Field label="Current password" htmlFor="current-password" error={form.formState.errors.current_password?.message}>
            <Input id="current-password" type="password" autoComplete="current-password" {...form.register('current_password')} />
          </Field>
          <Field label="New password" htmlFor="new-password" error={form.formState.errors.new_password?.message} hint="At least 8 characters.">
            <Input id="new-password" type="password" autoComplete="new-password" {...form.register('new_password')} />
          </Field>
          <Field label="Confirm new password" htmlFor="confirm-password" error={form.formState.errors.confirm_password?.message}>
            <Input id="confirm-password" type="password" autoComplete="new-password" {...form.register('confirm_password')} />
          </Field>
          <Button type="submit" loading={mutation.isPending} disabled={!form.formState.isDirty}>
            Update password
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

export function ProfilePage() {
  const profile = useProfile();
  const mutation = useUpdateProfile();
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: '',
      first_name: '',
      last_name: '',
      email: '',
      phone: '',
      job_title: '',
      department: '',
      organization: '',
      avatar_url: '',
      timezone: 'UTC',
      preferred_language: 'en',
    },
  });

  useEffect(() => {
    if (profile.data) form.reset(profileValuesFromUser(profile.data));
  }, [profile.data, form]);

  const submit = form.handleSubmit(async (values) => {
    setMessage(null);
    setError(false);
    try {
      await mutation.mutateAsync(toProfileUpdate(values));
      setMessage('Profile saved successfully.');
    } catch (cause) {
      setError(true);
      setMessage(cause instanceof Error ? cause.message : 'Unable to save your profile.');
    }
  });

  const cancel = () => {
    if (profile.data) form.reset(profileValuesFromUser(profile.data));
    setMessage(null);
    setError(false);
  };

  return (
    <>
      <PageHeader title="Profile Settings" description="Manage your personal details, locale, avatar, and password." />
      <AsyncContent
        isLoading={profile.isLoading}
        isError={profile.isError}
        error={profile.error}
        onRetry={() => void profile.refetch()}
        skeleton={<TableSkeleton rows={8} columns={2} />}
      >
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Personal details</CardTitle>
                <CardDescription>
                  You can edit your own profile. Role and account status are managed by administrators.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Banner message={message} error={error} />
                <form id="profile-form" onSubmit={submit} noValidate>
                  <ProfileFormFields form={form} disabled={mutation.isPending} />
                  <div className="mt-6 flex flex-wrap justify-end gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
                    <Button type="button" variant="outline" onClick={cancel} disabled={!form.formState.isDirty || mutation.isPending}>
                      <Undo2 className="h-3.5 w-3.5" /> Cancel
                    </Button>
                    <Button type="submit" loading={mutation.isPending} disabled={!form.formState.isDirty}>
                      Save profile
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
            <ChangePasswordCard />
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Account</CardTitle>
                <CardDescription>Read-only account metadata.</CardDescription>
              </CardHeader>
              <CardContent>
                <DialogSection title="Access">
                  <KeyValue label="Role" value={<Badge tone="blue">{profile.data?.role?.replace('_', ' ') ?? '—'}</Badge>} />
                  <KeyValue label="Status" value={profile.data?.is_active ? 'Active' : 'Inactive'} />
                  <KeyValue label="User ID" value={profile.data?.id ?? '—'} />
                  <KeyValue label="Created" value={formatDateTime(profile.data?.created_at)} />
                  <KeyValue label="Last updated" value={formatDateTime(profile.data?.updated_at)} />
                </DialogSection>
                <DisclaimerBanner>
                  Profile data is stored in the application database. Password hashes, API keys, and tokens are never
                  returned by profile or settings APIs.
                </DisclaimerBanner>
              </CardContent>
            </Card>
            <NotificationPanel />
          </div>
        </div>
      </AsyncContent>
    </>
  );
}
