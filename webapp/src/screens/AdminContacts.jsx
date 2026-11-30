import React, { useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { LANGS } from '../i18n.js'
import { BottomBar, Header, Icon } from '../ui.jsx'

// Владелец заполняет номера, соцсети и текст «О компании» — всё это видно в меню ☰
export default function AdminContacts() {
  const { me, contacts, setContacts, back } = useApp()
  const c = contacts || {}
  const [form, setForm] = useState({
    phones: c.phones?.length ? c.phones : [{ label: '', number: '' }],
    instagram: c.instagram || '',
    telegram: c.telegram || '',
    facebook: c.facebook || '',
    address: c.address || '',
    about: { uz: '', ru: '', tr: '', ...(c.about || {}) },
  })
  const [aboutLang, setAboutLang] = useState('ru')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!me.is_owner) return null
  const set = (patch) => setForm((f) => ({ ...f, ...patch }))
  const setPhone = (i, patch) => set({ phones: form.phones.map((p, j) => (j === i ? { ...p, ...patch } : p)) })

  const save = async () => {
    setBusy(true)
    setError('')
    try {
      const saved = await api.saveContacts({
        ...form,
        phones: form.phones.filter((p) => p.number.trim()).map((p) => ({ label: p.label.trim(), number: p.number.trim() })),
      })
      setContacts(saved)
      back()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <Header title="Контакты" />
      <p className="muted body-text">Это видно клиентам в меню ☰ и по команде /contacts в боте.</p>

      <div className="field">
        Телефоны
        <div className="stack-8">
          {form.phones.map((p, i) => (
            <div key={i} className="pack-row">
              <input className="input" style={{ flex: 0.8, minWidth: 0 }} placeholder="Подпись" value={p.label} onChange={(e) => setPhone(i, { label: e.target.value })} aria-label="Подпись" />
              <input className="input" style={{ flex: 1.4, minWidth: 0 }} type="tel" placeholder="+998 …" value={p.number} onChange={(e) => setPhone(i, { number: e.target.value })} aria-label="Номер" />
              <button className="icon-btn" onClick={() => set({ phones: form.phones.filter((_, j) => j !== i) })} aria-label="Убрать номер">
                <Icon name="trash" size={18} />
              </button>
            </div>
          ))}
          {form.phones.length < 6 && (
            <button className="dashed-btn" onClick={() => set({ phones: [...form.phones, { label: '', number: '' }] })}>
              <Icon name="plus" size={18} stroke={2.4} /> Добавить номер
            </button>
          )}
        </div>
      </div>

      <label className="field">
        Instagram
        <input className="input" placeholder="@yildiz_chemicals или ссылка" value={form.instagram} onChange={(e) => set({ instagram: e.target.value })} />
      </label>
      <label className="field">
        Telegram-канал
        <input className="input" placeholder="@канал или ссылка (необязательно)" value={form.telegram} onChange={(e) => set({ telegram: e.target.value })} />
      </label>
      <label className="field">
        Facebook
        <input className="input" placeholder="ссылка (необязательно)" value={form.facebook} onChange={(e) => set({ facebook: e.target.value })} />
      </label>
      <label className="field">
        Адрес
        <input className="input" placeholder="Город, улица, склад (необязательно)" value={form.address} onChange={(e) => set({ address: e.target.value })} />
      </label>

      <div className="field">
        О компании
        <div className="segmented" role="group" aria-label="Язык текста">
          {LANGS.map((l) => (
            <button key={l.id} aria-pressed={aboutLang === l.id} onClick={() => setAboutLang(l.id)}>
              {l.short}
              {form.about[l.id] ? '' : ' ·'}
            </button>
          ))}
        </div>
        <textarea
          className="input textarea"
          rows={4}
          value={form.about[aboutLang]}
          onChange={(e) => set({ about: { ...form.about, [aboutLang]: e.target.value } })}
          placeholder={`Пара предложений о компании (${aboutLang.toUpperCase()})`}
        />
      </div>

      {error && <p className="error-text">{error}</p>}

      <BottomBar>
        <button className="btn btn-primary" onClick={save} disabled={busy}>
          {busy ? 'Сохраняем…' : 'Сохранить'}
        </button>
      </BottomBar>
    </div>
  )
}
