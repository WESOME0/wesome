import React, { useEffect, useRef, useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { Header, Icon } from '../ui.jsx'

const LANG_TABS = [['uz', 'UZ'], ['ru', 'RU'], ['tr', 'TR']]

// Владелец решает, какие баннеры крутятся в каталоге и в каком порядке
export default function AdminBanners() {
  const { me, products, reload } = useApp()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const fileRef = useRef(null)

  const refresh = () => api.adminBanners().then(setItems).catch((e) => setError(e.message))
  useEffect(() => {
    refresh()
  }, [])

  // после любого изменения обновляем и ленту в каталоге
  const run = async (fn) => {
    setError('')
    try {
      await fn()
      await refresh()
      reload()
    } catch (e) {
      setError(e.message)
    }
  }

  const add = async (file) => {
    if (!file) return
    setBusy(true)
    await run(async () => {
      const { url } = await api.upload(file)
      await api.createBanner({ image_url: url, is_active: true })
    })
    setBusy(false)
    if (fileRef.current) fileRef.current.value = ''
  }

  const update = (b, patch) =>
    run(() => api.updateBanner(b.id, { image_url: b.image_url, images: b.images || {}, product_id: b.product_id, is_active: b.is_active, ...patch }))

  // версия баннера на языке клиента: узбекский / русский / турецкий
  const setLangImage = async (b, lng, file) => {
    if (!file) return
    setBusy(true)
    await run(async () => {
      const { url } = await api.upload(file)
      const images = { ...(b.images || {}), [lng]: url }
      await api.updateBanner(b.id, { image_url: b.image_url, images, product_id: b.product_id, is_active: b.is_active })
    })
    setBusy(false)
  }
  const dropLangImage = (b, lng) => {
    const images = { ...(b.images || {}) }
    delete images[lng]
    update(b, { images })
  }

  if (!me.is_owner) return null
  const active = items?.filter((b) => b.is_active).length || 0

  return (
    <div className="page">
      <Header title="Баннеры" />
      <p className="muted body-text">
        Картинки крутятся наверху каталога. Включите те, что нужны сейчас. Лучший размер: 1200 × 600 (2:1). Можно загрузить версии на узбекском, русском и турецком — клиент увидит баннер на своём языке. Анимированный WebP тоже работает.
      </p>

      <button className="dashed-btn" onClick={() => fileRef.current?.click()} disabled={busy}>
        <Icon name="plus" size={18} stroke={2.4} /> {busy ? 'Загружаем…' : 'Добавить баннер'}
      </button>
      <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => add(e.target.files?.[0])} />

      {error && <p className="error-text">{error}</p>}
      {!items && !error && <div className="spinner" />}
      {items && (
        <p className="muted small strong">
          Показывается: {active} из {items.length}
        </p>
      )}

      {items?.map((b, i) => (
        <div key={b.id} className={`card banner-admin ${b.is_active ? '' : 'inactive'}`}>
          <img className="banner-admin-img" src={b.image_url} alt="" />
          <div className="banner-langs">
            <span className="muted small">На языке клиента:</span>
            {LANG_TABS.map(([lng, label]) => (
              <span key={lng} className={`lang-slot ${b.images?.[lng] ? 'lang-slot-on' : ''}`}>
                <label className="lang-pick">
                  {b.images?.[lng] ? <img src={b.images[lng]} alt="" /> : <Icon name="upload" size={14} />}
                  {label}
                  <input type="file" accept="image/*" hidden disabled={busy} onChange={(e) => setLangImage(b, lng, e.target.files?.[0])} />
                </label>
                {b.images?.[lng] && (
                  <button className="lang-x" onClick={() => dropLangImage(b, lng)} aria-label={`Убрать ${label}`}>×</button>
                )}
              </span>
            ))}
          </div>
          <div className="toggle-row">
            <span className="stack-2 grow">
              <span className="row-name">Показывать</span>
              <span className="muted small">{b.is_active ? 'Крутится в каталоге' : 'Скрыт'}</span>
            </span>
            <button
              role="switch"
              aria-checked={b.is_active}
              aria-label="Показывать баннер"
              className={`switch ${b.is_active ? 'switch-on' : ''}`}
              onClick={() => update(b, { is_active: !b.is_active })}
            >
              <span />
            </button>
          </div>
          <div className="banner-admin-row">
            <select
              className="input pack-type"
              value={b.product_id || ''}
              onChange={(e) => update(b, { product_id: e.target.value ? Number(e.target.value) : null })}
              aria-label="При нажатии открыть товар"
            >
              <option value="">Без перехода на товар</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  → {p.name}
                </option>
              ))}
            </select>
            <button className="icon-btn" disabled={i === 0} onClick={() => run(() => api.moveBanner(b.id, -1))} aria-label="Выше">
              <Icon name="up" size={18} stroke={2.4} />
            </button>
            <button className="icon-btn" disabled={i === items.length - 1} onClick={() => run(() => api.moveBanner(b.id, 1))} aria-label="Ниже">
              <Icon name="down" size={18} stroke={2.4} />
            </button>
            <button
              className="icon-btn"
              onClick={() => window.confirm('Удалить баннер?') && run(() => api.deleteBanner(b.id))}
              aria-label="Удалить баннер"
            >
              <Icon name="trash" size={18} />
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
