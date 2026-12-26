import clsx from 'clsx'
import { BellRing, ClipboardCheck, CloudRainWind, Info, MessageCircleQuestion, ShieldX } from 'lucide-react'
import { NavLink, Outlet, ScrollRestoration } from 'react-router-dom'

const NAV = [
  { to: '/ask', label: 'Ask the forecast', icon: MessageCircleQuestion }, { to: '/fool', label: 'Fool the checker', icon: ShieldX }, { to: '/past', label: 'The storm of 2012', icon: CloudRainWind },
  { to: '/warn', label: 'When to warn', icon: BellRing }, { to: '/tests', label: 'Tests', icon: ClipboardCheck }, { to: '/limits', label: 'Limits', icon: Info },
]
export function Layout() {
  return (
    <div className="min-h-full flex flex-col">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus() }} className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:p-2">Skip to content</a>
      <div className="bg-sign text-night text-sm font-medium text-center px-4 py-1.5">A demonstration with a made-up forecast. For real flood warnings go to <a className="underline" href="https://www.gov.uk/check-flooding">gov.uk/check-flooding</a> or call Floodline, 0345 988 1188.</div>
      <header className="bg-night text-white">
        <div className="mx-auto max-w-[1500px] px-5 py-2.5 flex flex-wrap items-center gap-x-8 gap-y-2">
          <div className="flex items-center gap-3">
            <img src="./favicon.svg" alt="" className="h-9 w-9" />
            <div className="font-display font-semibold text-xl leading-none">StreetWater</div>
          </div>
          <nav className="flex gap-1 overflow-x-auto max-w-full" aria-label="Main">
            {NAV.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} className={({ isActive }) => clsx('flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-sign focus-visible:-outline-offset-2',
                isActive ? 'bg-white text-ink font-medium' : 'text-white/85 hover:bg-white/10')}><Icon size={15} aria-hidden /> {label}</NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="flex-1 mx-auto w-full max-w-[1500px] px-5 py-6 outline-none"><Outlet /></main>
      <footer className="border-t border-line text-xs text-ink-soft">
        <div className="mx-auto max-w-[1500px] px-5 py-3 flex flex-wrap gap-x-4 gap-y-1">
          <span>StreetWater 0.1.0 by Waqas Ahmad. A self-initiated demo, not affiliated with Loughborough University, Newcastle City Council or the Environment Agency.</span>
          <span>Ground heights: Environment Agency LIDAR, Open Government Licence v3.0. Streets and buildings © <a className="underline" href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>, ODbL.</span>
          <a className="underline" href="https://github.com/malikwaqas077/streetwater">Source on GitHub</a>
        </div>
      </footer>
      <ScrollRestoration />
    </div>
  )
}
