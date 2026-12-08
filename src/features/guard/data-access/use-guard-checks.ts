import { useQuery } from '@tanstack/react-query'

import { fetchChecks } from './guard-proxy'

export function useGuardChecks(mints: string[]) {
  const key = [...mints].sort().join(',')
  return useQuery({
    enabled: mints.length > 0,
    queryFn: () => fetchChecks(mints.slice(0, 20)),
    queryKey: ['guard-checks', key],
    refetchInterval: 5 * 60 * 1000,
    staleTime: 2 * 60 * 1000,
  })
}
