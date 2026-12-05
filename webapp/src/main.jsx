import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import { initTelegram } from './tg.js'
import './styles.css'

// Telegram иногда держит старую версию мини-аппа в кэше. Сверяем свой бандл с серверным
// и один раз перезагружаемся на свежую версию, если они разные.
function checkFresh() {
  const mine = [...document.scripts].map((s) => s.src).find((s) => /\/assets\/index-/.test(s))
  if (!mine) return
  fetch('/api/build?t=' + Date.now(), { cache: 'no-store' })
    .then((r) => r.json())
    .then(({ js }) => {
      if (!js || mine.endsWith(js)) return
      let tried = null
      try { tried = sessionStorage.getItem('reloadedFor') } catch {}
      if (tried === js) return
      try { sessionStorage.setItem('reloadedFor', js) } catch {}
      const u = new URL(location.href)
      u.searchParams.set('v', js)
      location.replace(u.toString())
    })
    .catch(() => {})
}

initTelegram()
checkFresh()
createRoot(document.getElementById('root')).render(<App />)
