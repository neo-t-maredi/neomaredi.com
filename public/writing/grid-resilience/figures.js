const byId = id => document.getElementById(id)
const theme = byId('article-theme')
function syncTheme() {
  const dark = document.documentElement.dataset.theme === 'dark'
  theme.textContent = dark ? 'Light' : 'Dark'
  theme.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme')
}
theme.hidden = false
syncTheme()
theme.addEventListener('click', () => {
  const root = document.documentElement
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
  try { localStorage.setItem('theme', root.dataset.theme) } catch { /* Theme still applies for this visit. */ }
  syncTheme()
})

// Both periods share a 40 GWh scale, including on narrow screens.
const periodSwitch = document.querySelector('.switch')
const reading = byId('reading')
const restriction = reading.textContent
const week = 'Over the whole week the order changes. Solar alone leaves 39.68 GWh unserved, compared with 21.60 GWh for gas alone. The two-site mix with gas still falls short for 32 hours.'
periodSwitch.hidden = false
for (const button of periodSwitch.children) {
  button.addEventListener('click', () => {
    const period = button.dataset.period
    for (const choice of periodSwitch.children) choice.setAttribute('aria-pressed', String(choice === button))
    for (const row of document.querySelectorAll('.bars tbody tr')) {
      const gwh = Number(row.dataset[period])
      row.querySelector('.bar span').style.width = (100 * gwh / 40) + '%'
      row.querySelector('.amount').textContent = gwh.toFixed(2)
      row.querySelector('.hours').textContent = period === 'shock' ? row.dataset.hours : row.dataset.weekHours
    }
    document.querySelector('.bars caption').textContent = 'Electricity shortfall over the ' + button.textContent
    reading.textContent = period === 'shock' ? restriction : week
  })
}

// Draw only the 11 import limits evaluated in the model. The table supplies MWh.
const rows = Array.from(byId('limits').tBodies[0].rows)
const values = rows.map(row => Array.from(row.cells, cell => Number(cell.textContent)))
const x = mw => 500 * mw / 250
const y = mwh => 180 * (18000 - mwh) / 6000
const curves = ['common', 'different']
for (const [i, name] of curves.entries()) {
  const points = values.map(v => [x(v[0]), y(v[i + 1])].join(','))
  byId(name + '-curve').setAttribute('points', points.join(' '))
}
const slider = byId('limit')
function updateLimit() {
  const idx = slider.valueAsNumber / Number(slider.step)
  const [limit, common, different] = values[idx]
  byId('limit-value').textContent = limit + ' MW'
  slider.setAttribute('aria-valuetext', limit + ' megawatts')
  byId('cursor').setAttribute('x1', x(limit))
  byId('cursor').setAttribute('x2', x(limit))
  for (const [i, name] of curves.entries()) {
    const mwh = values[idx][i + 1]
    const marker = document.querySelector('.marker.' + name)
    marker.style.left = (100 * x(limit) / 500) + '%'
    marker.style.top = (100 * y(mwh) / 180) + '%'
    byId(name + '-value').textContent = (mwh / 1000).toFixed(2) + ' GWh'
  }
  rows.forEach((row, n) => row.classList.toggle('selected', n === idx))
  const gap = Math.round(common - different).toLocaleString('en-GB')
  byId('difference').textContent = limit === 0
    ? 'With no transfer capacity, the receiving grid cannot use remote wind. Both profiles leave 17.29 GWh unserved.'
    : 'At ' + limit + ' MW, the milder remote lull reduces unserved energy by ' + gap + ' MWh compared with the same wind profile at both sites.'
}
slider.addEventListener('input', updateLimit)
document.querySelector('.control').hidden = false
document.querySelector('.line-chart').hidden = false
updateLimit()
