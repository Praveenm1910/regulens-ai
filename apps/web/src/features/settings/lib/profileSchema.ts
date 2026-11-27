import { z } from 'zod';
import type { ProfileUpdate, User } from '@/types/api';

const optionalText = (max: number) =>
  z.union([z.literal(''), z.string().trim().max(max, `Must be ${max} characters or fewer`)]);

const phonePattern = /^\+?[0-9 ()-]{7,25}$/;
const localePattern = /^[a-z]{2,8}(?:-[A-Za-z0-9]{2,4})?$/;
const avatarPattern = /^(https?:\/\/\S+|data:image\/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=]+)$/;

export const profileSchema = z.object({
  name: z.string().trim().min(2, 'Full name must be at least 2 characters').max(150),
  first_name: optionalText(80),
  last_name: optionalText(80),
  email: z.string().trim().min(1, 'Email is required').email('Enter a valid email address'),
  phone: z.union([z.literal(''), z.string().trim().regex(phonePattern, 'Enter a valid phone number')]),
  job_title: optionalText(120),
  department: optionalText(120),
  organization: optionalText(160),
  avatar_url: z.union([
    z.literal(''),
    z.string().regex(avatarPattern, 'Use an http(s) image URL or an uploaded image'),
  ]),
  timezone: z.string().refine((value) => {
    try {
      new Intl.DateTimeFormat('en', { timeZone: value });
      return true;
    } catch {
      return false;
    }
  }, 'Select a valid IANA timezone'),
  preferred_language: z.string().regex(localePattern, 'Use a locale such as en or en-GB'),
});

export type ProfileFormValues = z.infer<typeof profileSchema>;

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, 'Current password is required'),
    new_password: z.string().min(8, 'Password must be at least 8 characters').max(128),
    confirm_password: z.string().min(1, 'Confirm the new password'),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  });

export type ChangePasswordFormValues = z.infer<typeof changePasswordSchema>;

const nullable = (value: string | undefined): string | null => (value?.trim() ? value.trim() : null);

export function profileValuesFromUser(user: User): ProfileFormValues {
  return {
    name: user.name,
    first_name: user.first_name ?? '',
    last_name: user.last_name ?? '',
    email: user.email,
    phone: user.phone ?? '',
    job_title: user.job_title ?? '',
    department: user.department ?? '',
    organization: user.organization ?? '',
    avatar_url: user.avatar_url ?? '',
    timezone: user.timezone || 'UTC',
    preferred_language: user.preferred_language || 'en',
  };
}

export function toProfileUpdate(values: ProfileFormValues): ProfileUpdate {
  return {
    name: values.name.trim(),
    first_name: nullable(values.first_name),
    last_name: nullable(values.last_name),
    email: values.email.trim().toLowerCase(),
    phone: nullable(values.phone),
    job_title: nullable(values.job_title),
    department: nullable(values.department),
    organization: nullable(values.organization),
    avatar_url: nullable(values.avatar_url),
    timezone: values.timezone,
    preferred_language: values.preferred_language.trim(),
  };
}
