import { Redirect } from 'expo-router'

// Holdguard opens on the Guard tab.
export default function Index() {
  return <Redirect href="/guard" />
}
