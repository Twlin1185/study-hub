import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type { SettingsPatch, SettingsResponse } from './types'
import type { MutationErrorOpts } from './queryClient'

export const settingsKeys = {
  all: ['settings'] as const,
}

export function useSettings() {
  return useQuery({
    queryKey: settingsKeys.all,
    queryFn: () => api.get<SettingsResponse>('/settings'),
  })
}

export function useUpdateSettings(opts?: MutationErrorOpts) {
  const qc = useQueryClient()
  return useMutation({
    meta: { errorSurface: opts?.errorSurface, errorTitle: '설정을 저장하지 못했습니다' },
    mutationFn: (body: SettingsPatch) => api.put<SettingsResponse>('/settings', body),
    onSuccess: (data) => qc.setQueryData(settingsKeys.all, data),
  })
}
