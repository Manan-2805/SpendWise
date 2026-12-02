import { Suspense } from 'react'
import type { ReactNode } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useTheme } from 'next-themes'
import { LoaderCircle, LogOut, Moon, Sun } from 'lucide-react'
import { Link, NavLink, Navigate, Outlet, useNavigate } from 'react-router'
import { Brand } from './Brand'
import { clearAccount } from './query'
import { Button } from '@/components/ui/button'
import { Message } from '@/components/fields'
import { useSession } from '@/features/auth/session'
import { api, unwrap } from '@/lib/api/client'

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  const dark = resolvedTheme === 'dark'
  return <Button type="button" variant="ghost" size="icon" aria-label={dark ? 'Use light theme' : 'Use dark theme'}
    onClick={() => setTheme(dark ? 'light' : 'dark')}>
    {dark ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
  </Button>
}

function Header({ children, actions }: { children?: ReactNode; actions?: ReactNode }) {
  return <>
    <a href="#main-content" className="skip-link">Skip to content</a>
    <header className="app-header glass-surface">
      <div className="wrap nav-inner">
        <Brand />
        {children}
        <div className="header-controls" role="group" aria-label={actions ? 'Workspace controls' : 'Display controls'}>
          <ThemeToggle />
          {actions}
        </div>
      </div>
    </header>
  </>
}

function Content({ children, guest = false }: { children?: ReactNode; guest?: boolean }) {
  return <main className={`wrap app-main${guest ? ' guest-main' : ''}`} id="main-content" tabIndex={-1}>
    <Suspense fallback={<LoadingPage />}>{children ?? <Outlet />}</Suspense>
  </main>
}

function LoadingPage() {
  return <div className="route-loading" role="status">
    <LoaderCircle className="motion-safe:animate-spin" size={20} aria-hidden="true" />Loading page…
  </div>
}

export function GuestLayout() {
  return <Content guest>
    <div className="guest-controls"><Brand /><ThemeToggle /></div>
    <Outlet />
  </Content>
}

export function PublicLayout() {
  return <><Header /><Content /></>
}

export function WorkspaceLayout() {
  const session = useSession()
  const navigate = useNavigate()
  const logout = useMutation({
    mutationFn: async () => unwrap(await api.POST('/api/v1/auth/logout')),
    onSuccess: () => {
      clearAccount()
      void navigate('/login', { replace: true })
    },
  })
  if (session.isPending) return <><Header /><Content><LoadingPage /></Content></>
  if (session.isError) return <><Header /><Content>
    <Message error>{session.error.message}</Message>
    <Button variant="outline" onClick={() => void session.refetch()}>Try again</Button>
    <Link className="sw-link" to="/login">Sign in</Link>
  </Content></>
  if (!session.data) return <Navigate to="/login" replace />

  return <>
    <Header actions={<Button variant="destructive" size="icon" type="button"
      aria-label="Sign out" title="Sign out" onClick={() => logout.mutate()} disabled={logout.isPending}>
      {logout.isPending ? <LoaderCircle className="motion-safe:animate-spin" aria-hidden="true" /> : <LogOut aria-hidden="true" />}
    </Button>}>
      <nav className="main-links" aria-label="Main navigation">
        <NavLink to="/overview">Overview</NavLink>
        <NavLink to="/transactions">Transactions</NavLink>
        <NavLink to="/categories">Categories</NavLink>
        <NavLink to="/profile">Profile</NavLink>
      </nav>
    </Header>
    <Content>
      {logout.isError && <Message error>{logout.error.message}</Message>}
      <Outlet />
    </Content>
  </>
}

export function NotFound() {
  return <div className="surface stack"><h1>Page not found</h1><Link className="sw-link" to="/">Go home</Link></div>
}

export function RouteError() {
  return <><Header /><Content>
    <div className="surface stack"><h1>Could not load this page</h1>
      <p>Try reloading, or return to the home page.</p><Link className="sw-link" to="/">Go home</Link></div>
  </Content></>
}
