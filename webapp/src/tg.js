// Обёртка над Telegram WebApp SDK. Вне Telegram (локальная разработка) всё работает без него.
export const tg = window.Telegram?.WebApp

export function initTelegram() {
  if (!tg) return
  tg.ready()
  tg.expand()
  try {
    tg.setHeaderColor('#F3F5FB')
    tg.setBackgroundColor('#F3F5FB')
  } catch {
    /* старые клиенты Telegram */
  }
}

export function authHeader() {
  if (tg?.initData) return `tma ${tg.initData}`
  // Режим разработки: открыть http://localhost:5173/?dev=12345 (сервер должен работать с DEV_MODE=true)
  const params = new URLSearchParams(location.search)
  const dev = params.get('dev') || localStorage.getItem('devUser')
  if (dev) {
    localStorage.setItem('devUser', dev)
    return `tma dev:${dev}`
  }
  return ''
}

export function telegramLang() {
  const code = tg?.initDataUnsafe?.user?.language_code
  return ['uz', 'ru', 'tr'].includes(code) ? code : 'ru'
}

export function haptic(type = 'light') {
  try {
    tg?.HapticFeedback?.impactOccurred(type)
  } catch {
    /* нет поддержки */
  }
}

export function setBackButton(handler) {
  if (!tg?.BackButton) return () => {}
  if (!handler) {
    tg.BackButton.hide()
    return () => {}
  }
  tg.BackButton.show()
  tg.BackButton.onClick(handler)
  return () => tg.BackButton.offClick(handler)
}

// Просит у Telegram номер телефона пользователя. Возвращает Promise<string|null>.
export function requestPhone() {
  return new Promise((resolve) => {
    if (!tg?.requestContact) return resolve(null)
    tg.requestContact((ok, res) => {
      const phone = ok ? res?.responseUnsafe?.contact?.phone_number : null
      resolve(phone ? (phone.startsWith('+') ? phone : `+${phone}`) : null)
    })
  })
}

// Открыть внешнюю ссылку из мини-приложения (t.me — внутри Telegram, остальное — в браузере)
export function openLink(url) {
  try {
    if (url.startsWith('https://t.me/') && tg?.openTelegramLink) return tg.openTelegramLink(url)
    if (tg?.openLink) return tg.openLink(url)
  } catch {
    /* старые клиенты */
  }
  window.open(url, '_blank', 'noopener')
}
