import React, { useEffect, useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { TEXTS, packLabel } from '../i18n.js'
import { Badge, BottomBar, Header, Icon, ProductThumb } from '../ui.jsx'

// Экран владельца всегда на русском
const ru = TEXTS.ru

export default function Admin() {
  const { go, me } = useApp()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.adminProducts().then(setItems).catch((e) => setError(e.message))
  }, [])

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
          <button key={p.id} className={`row-card row-main ${p.is_active ? '' : 'inactive'}`} onClick={() => go('adminEdit', { product: p })}>
            <ProductThumb product={p} />
            <span className="row-text">
              <span className="row-name">{p.name}</span>
              <span className="muted small">
                {ru.cat[p.category]} · {p.packages.map((k) => packLabel(ru, k)).join(', ')}
                {!p.is_active && ' · скрыт'}
              </span>
              <Badge product={p} />
            </span>
          </button>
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
