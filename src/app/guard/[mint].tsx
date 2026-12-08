import { useLocalSearchParams } from 'expo-router'

import { GuardFeatureDetail } from '@/features/guard/guard-feature-detail'

export default function GuardAlert() {
  const { mint } = useLocalSearchParams<{ mint: string }>()
  return <GuardFeatureDetail mint={String(mint)} />
}
