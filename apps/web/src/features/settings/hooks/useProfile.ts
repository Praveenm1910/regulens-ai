import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { queryClient, queryKeys } from '@/lib/query';
import type { ChangePasswordRequest, Notification, ProfileUpdate, User } from '@/types/api';
import {
  changePassword,
  getMyProfile,
  getNotifications,
  markNotificationRead,
  updateMyProfile,
} from '../services/profile';

function syncAuthenticatedUser(user: User): void {
  queryClient.setQueryData(queryKeys.me, user);
}

export function useProfile() {
  return useQuery({ queryKey: queryKeys.profile, queryFn: getMyProfile });
}

export function useUpdateProfile() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: ProfileUpdate) => updateMyProfile(payload),
    onSuccess: (user) => {
      syncAuthenticatedUser(user);
      client.setQueryData(queryKeys.profile, user);
      void client.invalidateQueries({ queryKey: queryKeys.me });
      void client.invalidateQueries({ queryKey: queryKeys.adminUsers });
    },
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (payload: ChangePasswordRequest) => changePassword(payload),
  });
}

export function useNotifications(enabled = true) {
  return useQuery({
    queryKey: queryKeys.notifications,
    queryFn: () => getNotifications(50),
    enabled,
    refetchInterval: 60_000,
  });
}

export function useMarkNotificationRead() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (notificationId: number) => markNotificationRead(notificationId),
    onSuccess: () => {
      void client.setQueriesData<Notification[]>({ queryKey: queryKeys.notifications }, (current) =>
        current?.map((item) => ({ ...item, is_read: true })),
      );
    },
  });
}
