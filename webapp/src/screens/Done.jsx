import React, { useEffect, useMemo } from 'react'
import { useApp } from '../App.jsx'
import { Icon } from '../ui.jsx'

const COLORS = ['#3346d3', '#f2a900', '#e0533d', '#3aa45b', '#8a5cf6', '#1fb6c9']

// Конфетти: каждая частица летит из центра галочки под своим углом
function Confetti() {
  const bits = useMemo(
    () =>
      Array.from({ length: 28 }, (_, i) => {
        const a = (i / 28) * Math.PI * 2 + Math.random() * 0.3
        const r = 70 + Math.random() * 60
        return {
          '--x': `${Math.cos(a) * r}px`,
          '--y': `${Math.sin(a) * r - 30}px`,
          '--rot': `${Math.random() * 540 - 270}deg`,
          '--d': `${Math.random() * 0.15}s`,
          background: COLORS[i % COLORS.length],
          borderRadius: i % 3 === 0 ? '50%' : '2px',
        }
      }),
    [],
  )
  return (
    <span className="confetti" aria-hidden="true">
      {bits.map((st, i) => <i key={i} style={st} />)}
    </span>
  )
}

export default function Done({ orderId }) {
  const { t, reset, go } = useApp()
  useEffect(() => {
    try { window.Telegram?.WebApp?.HapticFeedback?.notificationOccurred('success') } catch { /* нет вибрации */ }
  }, [])
  return (
    <div className="page done-page">
      <div className="done-head">
        <span className="done-burst">
          <Confetti />
          <span className="done-circle"><Icon name="check" size={44} stroke={2.6} /></span>
        </span>
        <h1 className="done-thanks center">{t.thanks}</h1>
        <p className="done-soon center">{t.soon}</p>
        <p className="done-sub center">{t.sentTitle(orderId)}</p>
        <p className="body-text muted center done-fade">{t.sentText}</p>
      </div>
      <div className="stack-10 done-actions done-fade">
        <button className="btn btn-primary" onClick={() => reset('catalog')}>{t.toCatalog}</button>
        <button className="btn btn-outline" onClick={() => { reset('catalog'); go('orders') }}>{t.myOrders}</button>
      </div>
    </div>
  )
}
