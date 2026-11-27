import { useState, type ChangeEvent } from 'react';
import type { UseFormReturn } from 'react-hook-form';
import { Avatar } from '@/components/ui/avatar';
import { Field, Input, Select } from '@/components/ui/input';
import type { ProfileFormValues } from '../lib/profileSchema';

const TIMEZONES = [
  'UTC',
  'Asia/Kolkata',
  'Europe/London',
  'America/New_York',
  'America/Los_Angeles',
  'Europe/Berlin',
  'Australia/Sydney',
];

const LANGUAGES = [
  { value: 'en', label: 'English' },
  { value: 'en-GB', label: 'English (UK)' },
  { value: 'hi', label: 'Hindi' },
];

const MAX_AVATAR_BYTES = 700_000;

export function ProfileFormFields({
  form,
  disabled = false,
}: {
  form: UseFormReturn<ProfileFormValues>;
  disabled?: boolean;
}) {
  const { register, setValue, watch, formState: { errors } } = form;
  const [fileError, setFileError] = useState<string | null>(null);
  const avatarField = register('avatar_url');
  const avatarUrl = watch('avatar_url');
  const displayName = watch('name');

  const handleAvatar = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setFileError(null);
    if (file.size > MAX_AVATAR_BYTES) {
      setFileError('Choose an image smaller than 700 KB.');
      event.target.value = '';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      setValue('avatar_url', String(reader.result ?? ''), { shouldValidate: true, shouldDirty: true });
    };
    reader.onerror = () => setFileError('The image could not be read. Try another file.');
    reader.readAsDataURL(file);
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-4">
        <Avatar name={displayName || 'User'} src={avatarUrl || null} size="xl" data-testid="profile-avatar-preview" />
        <div className="space-y-1">
          <label htmlFor="avatar-file" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
            Avatar image
          </label>
          <Input
            id="avatar-file"
            type="file"
            accept="image/png,image/jpeg,image/gif,image/webp"
            disabled={disabled}
            onChange={handleAvatar}
            className="h-auto py-1.5 text-xs"
          />
          <p className="text-xs text-slate-500">PNG, JPEG, GIF or WebP up to 700 KB.</p>
          {fileError && <p className="text-xs text-red-600 dark:text-red-400" role="alert">{fileError}</p>}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Full name" htmlFor="profile-name" error={errors.name?.message}>
          <Input id="profile-name" disabled={disabled} aria-invalid={Boolean(errors.name)} {...register('name')} />
        </Field>
        <Field label="Email address" htmlFor="profile-email" error={errors.email?.message}>
          <Input id="profile-email" type="email" disabled={disabled} aria-invalid={Boolean(errors.email)} {...register('email')} />
        </Field>
        <Field label="First name" htmlFor="profile-first-name" error={errors.first_name?.message}>
          <Input id="profile-first-name" disabled={disabled} {...register('first_name')} />
        </Field>
        <Field label="Last name" htmlFor="profile-last-name" error={errors.last_name?.message}>
          <Input id="profile-last-name" disabled={disabled} {...register('last_name')} />
        </Field>
        <Field label="Phone" htmlFor="profile-phone" error={errors.phone?.message}>
          <Input id="profile-phone" type="tel" disabled={disabled} placeholder="+91 98765 43210" {...register('phone')} />
        </Field>
        <Field label="Job title" htmlFor="profile-job-title" error={errors.job_title?.message}>
          <Input id="profile-job-title" disabled={disabled} {...register('job_title')} />
        </Field>
        <Field label="Department" htmlFor="profile-department" error={errors.department?.message}>
          <Input id="profile-department" disabled={disabled} {...register('department')} />
        </Field>
        <Field label="Organization" htmlFor="profile-organization" error={errors.organization?.message}>
          <Input id="profile-organization" disabled={disabled} {...register('organization')} />
        </Field>
        <Field label="Timezone" htmlFor="profile-timezone" error={errors.timezone?.message}>
          <Select id="profile-timezone" disabled={disabled} {...register('timezone')}>
            {TIMEZONES.map((timezone) => (
              <option key={timezone} value={timezone}>{timezone}</option>
            ))}
          </Select>
        </Field>
        <Field label="Preferred language" htmlFor="profile-language" error={errors.preferred_language?.message}>
          <Select id="profile-language" disabled={disabled} {...register('preferred_language')}>
            {LANGUAGES.map((language) => (
              <option key={language.value} value={language.value}>{language.label}</option>
            ))}
          </Select>
        </Field>
      </div>

      <Field
        label="Avatar URL"
        htmlFor="profile-avatar-url"
        error={errors.avatar_url?.message}
        hint="Optional. Uploading an image fills this field with a base64 data URL."
      >
        <Input
          id="profile-avatar-url"
          disabled={disabled}
          placeholder="https://example.com/avatar.png"
          aria-invalid={Boolean(errors.avatar_url)}
          {...avatarField}
          onChange={(event) => avatarField.onChange(event)}
        />
      </Field>
    </div>
  );
}
