import React from 'react'
import { useApp } from '../App.jsx'
import { Icon } from '../ui.jsx'

export default function Done({ orderId }) {
  const { t, reset, go } = useApp()
  return (
    <div className="page done-page">
      <div className="done-head">
        <span className="done-circle"><Icon name="check" size={44} stroke={2.6} /></span>
        <h1 className="title-lg center">{t.sentTitle(orderId)}</h1>
        <p className="body-text muted center">{t.sentText}</p>
      </div>
      <div className="stack-10 done-actions">
        <button className="btn btn-primary" onClick={() => reset('catalog')}>{t.toCatalog}</button>
        <button className="btn btn-outline" onClick={() => { reset('catalog'); go('orders') }}>{t.myOrders}</button>
      </div>
    </div>
  )
}
