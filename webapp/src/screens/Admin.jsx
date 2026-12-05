import React, { useEffect, useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { TEXTS, packLabel } from '../i18n.js'
import { BottomBar, Header, Icon, ProductThumb } from '../ui.jsx'

// Экран владельца всегда на русском
const ru = TEXTS.ru

export default function Admin() {
  const { go, me } = useApp()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [saleFor, setSaleFor] = useState(null) // товар, для которого выбираем % скидки
  const [customPct, setCustomPct] = useState('')

  useEffect(() => {
    api.adminProducts().then(setItems).catch((e) => setError(e.message))
  }, [])

  // быстрые отметки «Новинка» / «Скидка» прямо из списка
  const patch = async (p, data) => {
    try {
      const upd = await api.setProductFlags(p.id, data)
      setItems((list) => list.map((x) => (x.id === p.id ? upd : x)))
    } catch (e) {
      setError(e.message)
    }
  }
  const toggleNew = (p) => patch(p, { is_new: !p.is_new })
  const toggleSale = (p) => {
    if (p.sale_percent) return patch(p, { sale_percent: 0 })
    setSaleFor(saleFor === p.id ? null : p.id)
  }
  const setSale = (p, v) => {
    setSaleFor(null)
    if (v >= 1 && v <= 99) patch(p, { sale_percent: v })
  }

  if (!me.is_owner) return null

  return (
    <div className="page">
      <Header title="Товары" />
      <div className="grid-2">
        <button className="btn-soft" onClick={() => go('adminBanners')}><Icon name="image" size={16} /> Баннеры</button>
        <button className="btn-soft" onClick={() => go('adminContacts')}><Icon name="phone" size={16} /> Контакты</button>
      </div>
      {error && <p className="error-text">{error}</p>}
      {!items && !error && <div className="spinner" />}
      <div className="list">
        {items?.map((p) => (
          <div key={p.id} className={`row-card admin-prod ${p.is_active ? '' : 'inactive'}`}>
            <button className="row-main admin-prod-main" onClick={() => go('adminEdit', { product: p })}>
              <ProductThumb product={p} />
              <span className="row-text">
                <span className="row-name">{p.name}</span>
                <span className="muted small">
                  {ru.cat[p.category]} · {p.packages.map((k) => packLabel(ru, k)).join(', ')}
                  {!p.is_active && ' · скрыт'}
                </span>
              </span>
            </button>
            <div className="admin-flags">
              <button className={`flag-btn ${p.is_new ? 'flag-new' : ''}`} onClick={() => toggleNew(p)}>
                {p.is_new ? '✓ ' : ''}Новинка
              </button>
              <button className={`flag-btn ${p.sale_percent ? 'flag-sale' : ''}`} onClick={() => toggleSale(p)}>
                {p.sale_percent ? `✓ Скидка −${p.sale_percent}%` : 'Скидка'}
              </button>
            </div>
            {saleFor === p.id && (
              <div className="sale-pick">
                {[5, 10, 15, 20, 30].map((v) => (
                  <button key={v} className="flag-btn" onClick={() => setSale(p, v)}>−{v}%</button>
                ))}
                <input
                  className="input sale-input"
                  inputMode="numeric"
                  placeholder="%"
                  value={customPct}
                  onChange={(e) => setCustomPct(e.target.value.replace(/\D/g, '').slice(0, 2))}
                />
                <button className="flag-btn flag-sale" onClick={() => { setSale(p, parseInt(customPct, 10)); setCustomPct('') }}>OK</button>
              </div>
            )}
          </div>
        ))}
      </div>
      <BottomBar>
        <button className="btn btn-primary" onClick={() => go('adminEdit', {})}>
          <Icon name="plus" size={20} stroke={2.4} /> Новый товар
        </button>
      </BottomBar>
    </div>
  )
}
