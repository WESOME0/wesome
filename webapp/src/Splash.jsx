import React from 'react'

// Заставка при входе: ваш логотип (без фона) проявляется, по нему пробегает блик,
// вокруг вспыхивают звёздочки, внизу Raicon и полоска загрузки.
export default function Splash({ leaving }) {
  return (
    <div className={`splash ${leaving ? 'splash-out' : ''}`} aria-hidden="true">
      <div className="splash-logo-wrap">
        <span className="splash-glow" />
        <div className="splash-logo">
          <img src="/yildiz-logo.webp" alt="" />
          <span className="splash-shine" />
        </div>
        <span className="spark spark-1" />
        <span className="spark spark-2" />
        <span className="spark spark-3" />
        <span className="spark spark-4" />
      </div>
      <div className="splash-bar"><span /></div>
      <img className="splash-foot" src="/raicon-logo.png" alt="" />
    </div>
  )
}
