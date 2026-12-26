import { useEffect, useState, type MouseEvent } from 'react'
import { HistoryPage } from './history/HistoryPage'
import { TrayPage } from './tray/TrayPage'
import { useTray } from './tray/useTray'
import { TrustPage } from './trust/TrustPage'

const PAGES = [
  { path: '/', name: 'Tray', Page: TrayPage },
  { path: '/history', name: 'History', Page: HistoryPage },
  { path: '/trust', name: 'How far to trust it', Page: TrustPage },
]

export default function App() {
  // Here and not in its page, so that a photo and its rings are still there after a look at the history.
  const tray = useTray()
  const [path, setPath] = useState(window.location.pathname)

  useEffect(() => {
    const follow = () => setPath(window.location.pathname)
    window.addEventListener('popstate', follow)
    return () => window.removeEventListener('popstate', follow)
  }, [])

  function go(event: MouseEvent, to: string) {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return
    event.preventDefault()
    window.history.pushState(null, '', to)
    setPath(to)
  }

  const { Page, name } = PAGES.find((page) => page.path === path) ?? PAGES[0]
  useEffect(() => {
    document.title = name === 'Tray' ? 'Lettuce stage reader' : `${name} · Lettuce stage reader`
  }, [name])

  return (
    <>
      <nav aria-label="Main">
        <a className="brand" href="/" onClick={(event) => go(event, '/')}>
          <img src="/assets/mark.svg" alt="" /> Lettuce stage reader
        </a>
        <ul>
          {PAGES.map((page) => (
            <li key={page.path}>
              <a
                href={page.path}
                aria-current={page.name === name ? 'page' : undefined}
                onClick={(event) => go(event, page.path)}
              >
                {page.name}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <Page tools={tray} />
    </>
  )
}
