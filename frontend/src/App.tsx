import { Route, Routes } from 'react-router'
import { Balances } from './screens/Balances.tsx'
import { Insights } from './screens/Insights.tsx'
import { NotFound } from './screens/NotFound.tsx'
import { Overview } from './screens/Overview.tsx'
import { Settings } from './screens/Settings.tsx'
import { Transactions } from './screens/Transactions.tsx'
import { Login } from './session/Login.tsx'
import { Shell } from './shell/Shell.tsx'

export function App() {
  return (
    <Routes>
      <Route path="login" element={<Login />} />
      <Route element={<Shell />}>
        <Route index element={<Overview />} />
        <Route path="insights" element={<Insights />} />
        <Route path="balances" element={<Balances />} />
        <Route path="transactions" element={<Transactions />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
