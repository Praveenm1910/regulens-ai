import { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { Pencil, Save } from 'lucide-react';
import { AsyncContent } from '@/components/common/states';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog } from '@/components/ui/dialog';
import { Select } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Table, TBody, TD, TH, THead, TR } from '@/components/ui/table';
import { TableSkeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/lib/auth';
import { formatDateTime } from '@/lib/utils';
import type { Role, User } from '@/types/api';
import {
  useAdminUpdateUserProfile,
  useAdminUsers,
  useUpdateUserAccess,
} from '../hooks/useSettings';
import { ProfileFormFields } from './ProfileFormFields';
import {
  profileSchema,
  profileValuesFromUser,
  toProfileUpdate,
  type ProfileFormValues,
} from '../lib/profileSchema';

const ROLES: Role[] = ['ADMIN', 'COMPLIANCE_OFFICER', 'CONTROL_OWNER', 'VIEWER'];

function UserProfileDialog({
  user,
  open,
  onClose,
}: {
  user: User;
  open: boolean;
  onClose: () => void;
}) {
  const mutation = useAdminUpdateUserProfile();
  const [message, setMessage] = useState<string | null>(null);
  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: profileValuesFromUser(user),
  });

  useEffect(() => {
    if (open) {
      form.reset(profileValuesFromUser(user));
      setMessage(null);
    }
  }, [open, user, form]);

  const submit = form.handleSubmit(async (values) => {
    setMessage(null);
    try {
      await mutation.mutateAsync({ userId: user.id, payload: toProfileUpdate(values) });
      setMessage('User profile saved.');
      form.reset(values);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Unable to save this profile.');
    }
  });

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={`Edit ${user.name}`}
      description="Administrators may update another user's profile without changing their password."
      footer={
        <>
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" form="admin-profile-form" loading={mutation.isPending}>Save profile</Button>
        </>
      }
    >
      {message && (
        <div className={`mb-4 rounded-md border p-3 text-sm ${message.startsWith('Unable') ? 'border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300' : 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300'}`} role="status">
          {message}
        </div>
      )}
      <form id="admin-profile-form" onSubmit={submit} noValidate>
        <ProfileFormFields form={form} />
      </form>
    </Dialog>
  );
}

function UserAccessRow({ user, onEditProfile }: { user: User; onEditProfile: (user: User) => void }) {
  const { user: currentUser } = useAuth();
  const mutation = useUpdateUserAccess();
  const [role, setRole] = useState<Role>(user.role);
  const [isActive, setIsActive] = useState(user.is_active);
  const [message, setMessage] = useState<string | null>(null);
  const dirty = role !== user.role || isActive !== user.is_active;

  useEffect(() => {
    setRole(user.role);
    setIsActive(user.is_active);
  }, [user.role, user.is_active]);

  const save = async () => {
    setMessage(null);
    try {
      await mutation.mutateAsync({
        userId: user.id,
        payload: { role, is_active: isActive, reason: 'Updated from admin settings' },
      });
      setMessage('Access updated.');
    } catch (error) {
      setRole(user.role);
      setIsActive(user.is_active);
      setMessage(error instanceof Error ? error.message : 'Unable to update access.');
    }
  };

  return (
    <TR data-testid={`admin-user-${user.id}`}>
        <TD>
          <div className="font-medium text-slate-800 dark:text-slate-100">{user.name}</div>
          <div className="text-xs text-slate-500">{user.email}</div>
          {message && <div className="mt-1 text-xs text-slate-500" role="status">{message}</div>}
        </TD>
        <TD>
          <Select
            aria-label={`Role for ${user.name}`}
            value={role}
            onChange={(event) => setRole(event.target.value as Role)}
          >
            {ROLES.map((option) => (
              <option key={option} value={option}>{option.replace('_', ' ')}</option>
            ))}
          </Select>
        </TD>
        <TD>
          <div className="flex items-center gap-2">
            <Switch
              checked={isActive}
              disabled={user.id === currentUser?.id}
              label={`Active status for ${user.name}`}
              onCheckedChange={setIsActive}
            />
            <Badge tone={isActive ? 'green' : 'red'}>{isActive ? 'Active' : 'Inactive'}</Badge>
          </div>
        </TD>
        <TD className="text-xs text-slate-500">{formatDateTime(user.updated_at ?? user.created_at)}</TD>
        <TD>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => onEditProfile(user)}>
              <Pencil className="h-3.5 w-3.5" /> Edit profile
            </Button>
            <Button type="button" size="sm" disabled={!dirty || mutation.isPending} loading={mutation.isPending} onClick={() => void save()}>
              <Save className="h-3.5 w-3.5" /> Save access
            </Button>
          </div>
        </TD>
    </TR>
  );
}

export function UserManagementPanel() {
  const users = useAdminUsers();
  const [editingUser, setEditingUser] = useState<User | null>(null);

  return (
    <Card>
      <CardHeader>
        <CardTitle>User &amp; role management</CardTitle>
        <CardDescription>
          Only administrators can change roles, account status, or another user's profile. Passwords are never shown.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <AsyncContent
          isLoading={users.isLoading}
          isError={users.isError}
          error={users.error}
          isEmpty={users.data?.length === 0}
          emptyTitle="No users found"
          emptyDescription="Registered accounts will appear here."
          onRetry={() => void users.refetch()}
          skeleton={<TableSkeleton rows={4} columns={5} />}
        >
          <div className="overflow-x-auto">
            <Table>
              <THead>
                <TR>
                  <TH>User</TH>
                  <TH>Role</TH>
                  <TH>Status</TH>
                  <TH>Updated</TH>
                  <TH>Actions</TH>
                </TR>
              </THead>
              <TBody>
                {users.data?.map((user) => (
                  <UserAccessRow key={user.id} user={user} onEditProfile={setEditingUser} />
                ))}
              </TBody>
            </Table>
          </div>
        </AsyncContent>
        {editingUser && (
          <UserProfileDialog user={editingUser} open onClose={() => setEditingUser(null)} />
        )}
      </CardContent>
    </Card>
  );
}
