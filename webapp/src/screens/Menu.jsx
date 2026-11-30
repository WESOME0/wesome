import React, { useState } from 'react'
import { useApp } from '../App.jsx'
import { LANGS } from '../i18n.js'
import { Icon } from '../ui.jsx'
import { openLink } from '../tg.js'

// Меню (кнопка ☰ в шапке): заявки, профиль, язык, о компании, телефоны и соцсети
export default function Menu() {
  const { t, lang, setLang, me, contacts, go, back } = useApp()
  const [open, setOpen] = useState(null) // 'lang' | 'about'
  const toggle = (k) => setOpen((o) => (o === k ? null : k))
  const c = contacts || { phones: [], about: {} }
  const aboutText = c.about?.[lang] || c.about?.ru || ''
  const socials = [
    { url: c.instagram, name: 'Instagram', icon: <InstagramIcon /> },
    { url: c.telegram, name: 'Telegram', icon: <TelegramIcon /> },
    { url: c.facebook, name: 'Facebook', icon: <FacebookIcon /> },
  ].filter((s) => s.url)

  return (
    <div className="page menu-page">
      <div className="top-row">
        <img className="top-logo" src="/yildiz-logo.webp" alt="Yildiz Chemicals" />
        <button className="menu-btn" onClick={back} aria-label="Закрыть меню">
          <Icon name="close" size={22} />
        </button>
      </div>

      <div className="stack-10">
        <button className="menu-row" onClick={() => go('orders')}>
          <Icon name="list" size={20} />
          <span className="grow">{t.myOrders}</span>
          <Icon name="external" size={18} />
        </button>
        <button className="menu-row" onClick={() => go('register')}>
          <Icon name="user" size={20} />
          <span className="grow">{t.myProfile}</span>
          <Icon name="external" size={18} />
        </button>

        {(aboutText || c.address) && (
          <div className="menu-group">
            <button className="menu-row" aria-expanded={open === 'about'} onClick={() => toggle('about')}>
              <Icon name="info" size={20} />
              <span className="grow">{t.about}</span>
              <Icon name={open === 'about' ? 'up' : 'down'} size={18} stroke={2.2} />
            </button>
            {open === 'about' && (
              <div className="menu-panel">
                {aboutText && <p className="body-text pre-line">{aboutText}</p>}
                {c.address && <p className="body-text strong">📍 {c.address}</p>}
              </div>
            )}
          </div>
        )}

        <div className="menu-group">
          <button className="menu-row" aria-expanded={open === 'lang'} onClick={() => toggle('lang')}>
            <Icon name="globe" size={20} />
            <span className="grow center">{LANGS.find((l) => l.id === lang)?.name}</span>
            <Icon name={open === 'lang' ? 'up' : 'down'} size={18} stroke={2.2} />
          </button>
          {open === 'lang' && (
            <div className="menu-panel grid-3">
              {LANGS.map((l) => (
                <button
                  key={l.id}
                  className="option-chip"
                  aria-pressed={lang === l.id}
                  onClick={() => {
                    setLang(l.id)
                    setOpen(null)
                  }}
                >
                  {l.name}
                </button>
              ))}
            </div>
          )}
        </div>

        {me.is_owner && (
          <button className="menu-row menu-row-owner" onClick={() => go('admin')}>
            <Icon name="gear" size={20} />
            <span className="grow">{t.manage}</span>
            <Icon name="external" size={18} />
          </button>
        )}
      </div>

      <div className="menu-bottom">
        {c.phones.map((p, i) => (
          <a key={i} className="menu-row menu-phone" href={`tel:${p.number.replace(/[^\d+]/g, '')}`}>
            <Icon name="phone" size={20} />
            <span className="grow center">
              {p.label && <span className="muted small strong block">{p.label}</span>}
              <span className="phone-num">{p.number}</span>
            </span>
            <Icon name="external" size={18} />
          </a>
        ))}

        {socials.length > 0 && (
          <div className="socials">
            <span className="section-title-sm">{t.socials}</span>
            <div className="socials-row">
              {socials.map((s) => (
                <button key={s.name} className="social-btn" onClick={() => openLink(s.url)} aria-label={s.name}>
                  {s.icon}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function InstagramIcon() {
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
      <defs>
        <linearGradient id="igGrad" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0" stopColor="#FEDA75" />
          <stop offset=".35" stopColor="#FA7E1E" />
          <stop offset=".6" stopColor="#D62976" />
          <stop offset=".85" stopColor="#962FBF" />
          <stop offset="1" stopColor="#4F5BD5" />
        </linearGradient>
      </defs>
      <rect width="44" height="44" rx="12" fill="url(#igGrad)" />
      <rect x="11" y="11" width="22" height="22" rx="7" fill="none" stroke="#fff" strokeWidth="2.6" />
      <circle cx="22" cy="22" r="5.5" fill="none" stroke="#fff" strokeWidth="2.6" />
      <circle cx="28.6" cy="15.4" r="1.6" fill="#fff" />
    </svg>
  )
}

function TelegramIcon() {
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
      <circle cx="22" cy="22" r="22" fill="#2AABEE" />
      <path d="M10.5 21.4 31 13.5c1-.4 1.9.2 1.6 1.7l-3.5 16.4c-.3 1.2-1 1.5-2 .9l-5.4-4-2.6 2.5c-.3.3-.5.5-1.1.5l.4-5.5 10-9c.4-.4-.1-.6-.7-.2l-12.3 7.7-5.3-1.7c-1.1-.3-1.2-1.1.2-1.7Z" fill="#fff" />
    </svg>
  )
}

function FacebookIcon() {
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
      <circle cx="22" cy="22" r="22" fill="#1877F2" />
      <path d="M24.3 35V23.6h3.8l.6-4.4h-4.4v-2.8c0-1.3.4-2.1 2.2-2.1h2.3v-3.9c-.4-.1-1.8-.2-3.4-.2-3.3 0-5.6 2-5.6 5.8v3.2h-3.8v4.4h3.8V35h4.5Z" fill="#fff" />
    </svg>
  )
}
