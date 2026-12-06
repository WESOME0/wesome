import React, { useRef, useState } from 'react'
import { useApp } from '../App.jsx'
import { api } from '../api.js'
import { CATEGORIES, LANGS, PACK_TYPES, TEXTS } from '../i18n.js'
import { BottomBar, Header, Icon, ProductThumb } from '../ui.jsx'

const ru = TEXTS.ru

const EMPTY = {
  name: '',
  category: 'reactive',
  description: { uz: '', ru: '', tr: '' },
  swatch: '#3346D3',
  photo_url: null,
  photos: [],
  tds_url: null,
  msds_url: null,
  packages: [{ type: 'bag', kg: 25 }],
  is_new: true,
  sale_percent: null,
  is_active: true,
}

export default function AdminEdit({ product }) {
  const { back, reload } = useApp()
  const [form, setForm] = useState(() =>
    product ? { ...EMPTY, ...product, photos: product.photos?.length ? product.photos : product.photo_url ? [product.photo_url] : [] } : EMPTY,
  )
  const [descLang, setDescLang] = useState('ru')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const isDye = form.category !== 'chem'

  const set = (patch) => setForm((f) => ({ ...f, ...patch }))

  // Фасовки: вид тары + вес вручную
  const setPack = (i, patch) => set({ packages: form.packages.map((p, j) => (j === i ? { ...p, ...patch } : p)) })
  const removePack = (i) => set({ packages: form.packages.filter((_, j) => j !== i) })
  const addPack = () => set({ packages: [...form.packages, { type: 'drum', kg: '' }] })
  const parseKg = (v) => parseFloat(String(v).replace(',', '.'))

  const upload = async (file, field) => {
    if (!file) return
    setError('')
    try {
      const { url } = await api.upload(file)
      set({ [field]: url })
    } catch (e) {
      setError(e.message)
    }
  }

  // Галерея: до 6 фото, первое — главное (оно же в каталоге)
  const photos = form.photos || []
  const addPhoto = async (file) => {
    if (!file) return
    setError('')
    try {
      const { url } = await api.upload(file)
      setForm((f) => ({ ...f, photos: [...(f.photos || []), url].slice(0, 6) }))
    } catch (e) {
      setError(e.message)
    }
  }
  const removePhoto = (i) => set({ photos: photos.filter((_, j) => j !== i) })
  const makeMain = (i) => set({ photos: [photos[i], ...photos.filter((_, j) => j !== i)] })

  const save = async () => {
    if (!form.name.trim()) return setError('Введите название')
    if (!form.packages.length) return setError('Добавьте хотя бы одну фасовку')
    const packages = form.packages.map((p) => ({ type: p.type, kg: parseKg(p.kg), variant: p.variant?.trim() || null, photo: p.variant?.trim() ? p.photo || null : null }))
    if (packages.some((p) => !(p.kg > 0))) return setError('Укажите вес каждой фасовки в кг')
    setBusy(true)
    setError('')
    const payload = {
      name: form.name,
      category: form.category,
      description: form.description,
      swatch: isDye && !photos.length ? form.swatch : null,
      photos,
      photo_url: photos[0] || null,
      tds_url: form.tds_url,
      msds_url: form.msds_url,
      packages,
      is_new: form.is_new,
      sale_percent: form.sale_percent || null,
      is_active: form.is_active,
    }
    try {
      if (product?.id) await api.updateProduct(product.id, payload)
      else await api.createProduct(payload)
      await reload()
      back()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!window.confirm(`Удалить «${product.name}» насовсем? Вернуть будет нельзя. Чтобы просто убрать из каталога, выключите «Показывать в каталоге».`)) return
    setBusy(true)
    setError('')
    try {
      await api.deleteProduct(product.id)
      await reload()
      back()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <Header
        title={product?.id ? 'Редактировать' : 'Новый товар'}
        right={product?.id && (
          <button className="icon-btn icon-btn-danger" onClick={remove} disabled={busy} aria-label="Удалить товар">
            <Icon name="trash" size={20} />
          </button>
        )}
      />

      <div className="field">
        Фото товара
        <span className="muted normal">До 6 фото с разных сторон. Первое — главное, его видно в каталоге.</span>
        <div className="photo-grid">
          {photos.map((u, i) => (
            <div key={u} className="photo-cell">
              <img src={u} alt="" />
              {i === 0 ? (
                <span className="photo-main">Главное</span>
              ) : (
                <button className="photo-make-main" onClick={() => makeMain(i)} aria-label="Сделать главным">★ Главным</button>
              )}
              <button className="photo-del" onClick={() => removePhoto(i)} aria-label="Убрать фото">
                <Icon name="close" size={14} stroke={2.6} />
              </button>
            </div>
          ))}
          {photos.length < 6 && (
            <div className="photo-cell photo-add">
              <FilePick label="Фото" accept="image/*" onFile={addPhoto} icon="plus" />
            </div>
          )}
        </div>
        {isDye && !photos.length && (
          <label className="color-pick">
            <input type="color" value={form.swatch || '#3346D3'} onChange={(e) => set({ swatch: e.target.value.toUpperCase() })} />
            Или цвет оттенка {form.swatch}
          </label>
        )}
      </div>

      <label className="field">
        Название
        <input className="input" value={form.name} onChange={(e) => set({ name: e.target.value })} placeholder="Reactive Blue BRF" />
      </label>

      <div className="field">
        Категория
        <div className="wrap-8">
          {CATEGORIES.map((c) => (
            <button key={c} className="chip" aria-pressed={form.category === c} onClick={() => set({ category: c })}>
              {ru.cat[c]}
            </button>
          ))}
        </div>
      </div>

      <div className="field">
        Описание
        <div className="segmented" role="group" aria-label="Язык описания">
          {LANGS.map((l) => (
            <button key={l.id} aria-pressed={descLang === l.id} onClick={() => setDescLang(l.id)}>
              {l.short}
              {form.description[l.id] ? '' : ' ·'}
            </button>
          ))}
        </div>
        <textarea
          className="input textarea"
          rows={4}
          value={form.description[descLang]}
          onChange={(e) => set({ description: { ...form.description, [descLang]: e.target.value } })}
          placeholder={`Описание (${descLang.toUpperCase()})`}
        />
      </div>

      <div className="field">
        Фасовки
        <span className="muted normal">Выберите тару и впишите вес одной упаковки. Если одна фасовка бывает из разных стран — выберите страну.</span>
        <div className="stack-8">
          {form.packages.map((pk, i) => (
            <div key={i} className="pack-row">
              <select className="input pack-type" value={pk.type} onChange={(e) => setPack(i, { type: e.target.value })} aria-label="Тара">
                {PACK_TYPES.map((tp) => (
                  <option key={tp} value={tp}>{ru.packType[tp]}</option>
                ))}
              </select>
              <input
                className="input pack-kg"
                inputMode="decimal"
                placeholder="вес"
                value={pk.kg}
                onChange={(e) => setPack(i, { kg: e.target.value.replace(/[^0-9.,]/g, '') })}
                aria-label="Вес, кг"
              />
              <span className="pack-unit">кг</span>
              <select className="input pack-var" value={pk.variant || ''} onChange={(e) => setPack(i, { variant: e.target.value || null })} aria-label="Вариант">
                <option value="">—</option>
                {Object.entries(ru.variant).map(([k, v]) => (
                  <option key={k} value={k}>{v}</option>
                ))}
              </select>
              <button className="icon-btn" onClick={() => removePack(i)} aria-label="Убрать фасовку">
                <Icon name="trash" size={18} />
              </button>
            </div>
          ))}
          <button className="dashed-btn" onClick={addPack}>
            <Icon name="plus" size={18} stroke={2.4} /> Добавить фасовку
          </button>
        </div>
      </div>

      <div className="card">
        <Toggle title="Новинка" sub="Показать в разделе «Новинки»" on={form.is_new} onChange={(v) => set({ is_new: v })} />
        <div className="divider" />
        <Toggle title="Скидка" sub="Показать в разделе «Скидки»" on={!!form.sale_percent} onChange={(v) => set({ sale_percent: v ? 10 : null })} />
        {!!form.sale_percent && (
          <label className="field pad-x">
            Размер скидки, %
            <input
              className="input"
              inputMode="numeric"
              value={form.sale_percent}
              onChange={(e) => set({ sale_percent: Math.max(1, Math.min(99, parseInt(e.target.value.replace(/\D/g, '') || '1', 10))) })}
            />
          </label>
        )}
        <div className="divider" />
        <Toggle title="Показывать в каталоге" sub="Выключите, чтобы скрыть товар от клиентов" on={form.is_active} onChange={(v) => set({ is_active: v })} />
      </div>

      <div className="field">
        Документы
        <div className="grid-2">
          <FilePick label={form.tds_url ? 'TDS ✓' : 'TDS (PDF)'} accept="application/pdf" onFile={(f) => upload(f, 'tds_url')} icon="upload" />
          <FilePick label={form.msds_url ? 'MSDS ✓' : 'MSDS (PDF)'} accept="application/pdf" onFile={(f) => upload(f, 'msds_url')} icon="upload" />
        </div>
      </div>

      {product?.id && (
        <button className="btn btn-danger" onClick={remove} disabled={busy}>
          Удалить товар
        </button>
      )}

      {error && <p className="error-text">{error}</p>}

      <BottomBar>
        <button className="btn btn-primary" onClick={save} disabled={busy}>
          {busy ? 'Сохраняем…' : 'Сохранить и показать в каталоге'}
        </button>
      </BottomBar>
    </div>
  )
}

function Toggle({ title, sub, on, onChange }) {
  return (
    <div className="toggle-row">
      <span className="stack-2 grow">
        <span className="row-name">{title}</span>
        <span className="muted small">{sub}</span>
      </span>
      <button role="switch" aria-checked={on} aria-label={title} className={`switch ${on ? 'switch-on' : ''}`} onClick={() => onChange(!on)}>
        <span />
      </button>
    </div>
  )
}

function FilePick({ label, accept, onFile, icon }) {
  const ref = useRef(null)
  return (
    <>
      <button className="dashed-btn" onClick={() => ref.current?.click()}>
        <Icon name={icon} size={18} /> {label}
      </button>
      <input ref={ref} type="file" accept={accept} hidden onChange={(e) => onFile(e.target.files?.[0])} />
    </>
  )
}
