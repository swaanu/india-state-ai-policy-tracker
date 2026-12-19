const byId = id => document.getElementById(id)
const {rows, sources, notes} = tracker
const states = [...new Set(rows.map(r => r.state))].sort()
const filters = ['state', 'category', 'stage']
const reports = rows.reduce((total, r) => total + r.report_count, 0)
const dates = new Intl.DateTimeFormat('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})
const format = date => dates.format(new Date(date))

function element(tag, text, style) {
  const node = document.createElement(tag)
  if (text) node.textContent = text
  if (style) node.className = style
  return node
}

byId('overview').textContent = `${reports} reports cover ${rows.length} actions across ${states.length} states. Select an action to read the coverage and see why it counts.`
for (const key of filters) {
  const values = [...new Set(rows.map(row => row[key]))].sort()
  values.forEach(value => byId(key).add(new Option(value)))
}

const totals = states.map(state => {
  const actions = rows.filter(r => r.state === state)
  const count = actions.reduce((total, r) => total + r.report_count, 0)
  return {state, reports: count, actions: actions.length}
})
const maxReports = Math.max(...totals.map(t => t.reports))

for (const total of totals) {
  const button = element('button', null, 'bar')
  button.setAttribute('aria-label', `${total.state}, ${total.reports} reports, ${total.actions} actions`)
  const track = element('span', null, 'track')
  track.style.width = 100 * total.reports / maxReports + '%'
  const fill = element('span')
  fill.style.width = 100 * total.actions / total.reports + '%'
  track.append(fill)
  const chart = element('span')
  chart.append(track)
  button.append(element('span', total.state), chart, element('span', total.reports), element('b', total.actions))
  button.onclick = () => {
    byId('state').value = byId('state').value === total.state ? '' : total.state
    render()
  }
  byId('bars').append(button)
}

function entry(row) {
  const item = element('details')
  const head = element('summary')
  const place = element('div', null, 'place')
  place.append(element('strong', row.state), element('time', format(row.date)))
  const main = element('div', null, 'action')
  main.append(element('h2', row.title), element('p', row.summary))
  const tags = element('div', null, 'tags')
  tags.append(element('span', row.category), element('span', row.stage))
  const label = row.report_count === 1 ? '1 report' : row.report_count + ' reports'
  head.append(place, main, tags, element('span', label, 'expand'))
  const links = element('div', null, 'links')
  if (notes[row.event_id]) links.append(element('p', notes[row.event_id]))
  for (const article of sources[row.event_id]) {
    const link = element('a')
    link.href = article.url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    link.append(element('b', article.source + ' · ' + format(article.date)), element('span', article.headline + ' ↗'))
    links.append(link)
  }
  item.append(head, links)
  return item
}

function render() {
  const query = byId('query').value.toLowerCase().trim()
  const active = filters.filter(key => byId(key).value)
  const selected = rows.filter(row => {
    if (active.some(key => row[key] !== byId(key).value)) return false
    const text = [row.title, row.state, row.summary, row.stage, row.category,
      ...sources[row.event_id].map(s => s.source + ' ' + s.headline)]
    return text.join(' ').toLowerCase().includes(query)
  })
  if (byId('order').value === 'asc') selected.reverse()
  const count = selected.reduce((sum, row) => sum + row.report_count, 0)
  byId('count').textContent = `${selected.length} of ${rows.length} actions · ${count} report${count === 1 ? '' : 's'}`
  byId('results').replaceChildren(...selected.map(entry))
  if (!selected.length) byId('results').append(element('p', 'No matching actions. Try another term or clear the filters.', 'empty'))
  document.querySelectorAll('.bar').forEach((button, i) => button.setAttribute('aria-pressed', byId('state').value === states[i]))
  byId('reset').disabled = !active.length && !query && byId('order').value === 'desc'
}

byId('reset').onclick = () => {
  byId('query').value = ''
  document.querySelectorAll('select').forEach(s => s.selectedIndex = 0)
  render()
}
byId('about').onclick = () => byId('method').showModal()
document.querySelectorAll('select,input').forEach(field => field.oninput = render)
render()
