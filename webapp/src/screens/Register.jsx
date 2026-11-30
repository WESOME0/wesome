import React, { useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { LANGS } from '../i18n.js'
import { BottomBar } from '../ui.jsx'
import { requestPhone, tg } from '../tg.js'

export default function Register({ first }) {
  const { t, lang, setLang, me, setMe, reset, back } = useApp()
  const c = me.client || {}
  const tgUser = tg?.initDataUnsafe?.user
  const [form, setForm] = useState({
    company: c.company || '',
    contact_name: c.contact_name || [tgUser?.first_name, tgUser?.last_name].filter(Boolean).join(' '),
    phone: c.phone || '',
    city: c.city || '',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const fromTelegram = async () => {
    const phone = await requestPhone()
    if (phone) setForm((f) => ({ ...f, phone }))
  }

  const submit = async (e) => {
    e.preventDefault()
    if (!form.company.trim() || !form.contact_name.trim() || form.phone.trim().length < 5) {
      setError(t.required)
      return
    }
    setBusy(true)
    setError('')
    try {
      const res = await api.register({ ...form, lang })
      setMe(res)
      if (first) reset('catalog')
      else back()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="page page-flush" onSubmit={submit}>
      {first && (
        <div className="reg-hero">
          <img src="/yildiz-logo.webp" alt="Yildiz Chemicals" />
        </div>
      )}
      <div className={`page-body ${first ? 'reg-body' : ''}`}>
        <div className="stack-4">
          <h1 className="title-md">{t.regTitle}</h1>
          <p className="muted body-text">{t.regSub}</p>
        </div>

        <div className="grid-3" role="group" aria-label="Language">
          {LANGS.map((l) => (
            <button type="button" key={l.id} className="option-chip" aria-pressed={lang === l.id} onClick={() => setLang(l.id)}>
              {l.name}
            </button>
          ))}
        </div>

        <label className="field">
          {t.company}
          <input className="input" value={form.company} onChange={set('company')} autoComplete="organization" />
        </label>
        <label className="field">
          {t.contact}
          <input className="input" value={form.contact_name} onChange={set('contact_name')} autoComplete="name" />
        </label>
        <label className="field">
          {t.phone}
          <span className="row-8">
            <input className="input" type="tel" value={form.phone} onChange={set('phone')} placeholder="+998 …" autoComplete="tel" />
            {tg?.requestContact && (
              <button type="button" className="btn-soft" onClick={fromTelegram}>
                {t.fromTelegram}
              </button>
            )}
          </span>
        </label>
        <label className="field">
          {t.city}
          <input className="input" value={form.city} onChange={set('city')} autoComplete="address-level2" />
        </label>

        {error && <p className="error-text">{error}</p>}
      </div>

      <BottomBar>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {first ? t.continue : t.save}
        </button>
      </BottomBar>
    </form>
  )
}
