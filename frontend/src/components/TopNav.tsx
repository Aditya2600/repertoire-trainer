import { Link, useLocation } from 'react-router-dom'

export default function TopNav() {
  const loc = useLocation()
  const isActive = (to: string) =>
    to === '/' ? loc.pathname === '/' : loc.pathname.startsWith(to)

  const navLink = (to: string, label: string) => (
    <Link
      to={to}
      className={`rounded-md px-3 py-2 text-sm font-medium transition ${
        isActive(to) ? 'bg-white/20' : 'hover:bg-white/10'
      }`}
    >
      {label}
    </Link>
  )

  return (
    <header className="sticky top-0 z-40 bg-blue-600 text-white shadow-sm">
      <div className="mx-auto flex h-14 max-w-screen-2xl items-center gap-2 px-4">
        <Link
          to="/"
          className="mr-4 flex items-center gap-2 text-lg font-extrabold tracking-tight"
        >
          <span className="text-2xl leading-none">♞</span>
          <span>
            Repertoire<span className="font-light">Trainer</span>
          </span>
        </Link>
        {navLink('/', 'Dashboard')}
        {navLink('/courses', 'Courses')}
        <div className="ml-auto grid h-8 w-8 place-items-center rounded-full bg-white/20 text-sm font-semibold">
          A
        </div>
      </div>
    </header>
  )
}
