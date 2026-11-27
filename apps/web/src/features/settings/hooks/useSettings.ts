import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { queryKeys } from '@/lib/query';
import type {
  ProfileUpdate,
  SettingUpdatePayload,
  UserAccessUpdate,
} from '@/types/api';
import {
  adminUpdateUserProfile,
  getAdminSettings,
  getSettingHistory,
  getSettingVersions,
  listAdminUsers,
  resetSetting,
  updateSetting,
  updateUserAccess,
  validateSetting,
} from '../services/settings';

export { useHealth } from '@/features/dashboard/hooks/useDashboard';

function useInvalidateConfiguration() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminSettings });
    void queryClient.invalidateQueries({ queryKey: ['admin', 'settings', 'history'] });
    void queryClient.invalidateQueries({ queryKey: queryKeys.settingVersions });
    void queryClient.invalidateQueries({ queryKey: queryKeys.health });
    void queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.summary });
    void queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.reviewQueue });
  };
}

export function useAdminSettings() {
  return useQuery({ queryKey: queryKeys.adminSettings, queryFn: getAdminSettings });
}

export function useSettingHistory(params: Record<string, unknown> = {}, enabled = true) {
  return useQuery({
    queryKey: queryKeys.settingHistory(params),
    queryFn: () => getSettingHistory(params),
    enabled,
  });
}

export function useSettingVersions() {
  return useQuery({ queryKey: queryKeys.settingVersions, queryFn: getSettingVersions });
}

export function useValidateSetting() {
  return useMutation({
    mutationFn: ({ section, key, value }: { section: string; key: string; value: unknown }) =>
      validateSetting(section, key, value),
  });
}

export function useUpdateSetting() {
  const invalidate = useInvalidateConfiguration();
  return useMutation({
    mutationFn: ({
      section,
      key,
      payload,
    }: {
      section: string;
      key: string;
      payload: SettingUpdatePayload;
    }) => updateSetting(section, key, payload),
    onSuccess: invalidate,
  });
}

export function useResetSetting() {
  const invalidate = useInvalidateConfiguration();
  return useMutation({
    mutationFn: ({
      section,
      key,
      reason,
    }: {
      section: string;
      key: string;
      reason?: string | null;
    }) => resetSetting(section, key, reason),
    onSuccess: invalidate,
  });
}

export function useAdminUsers(enabled = true) {
  return useQuery({ queryKey: queryKeys.adminUsers, queryFn: listAdminUsers, enabled });
}

export function useUpdateUserAccess() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, payload }: { userId: number; payload: UserAccessUpdate }) =>
      updateUserAccess(userId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminUsers });
      void queryClient.invalidateQueries({ queryKey: queryKeys.me });
    },
  });
}

export function useAdminUpdateUserProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, payload }: { userId: number; payload: ProfileUpdate }) =>
      adminUpdateUserProfile(userId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminUsers });
      void queryClient.invalidateQueries({ queryKey: queryKeys.me });
    },
  });
}
