const byId = id => document.getElementById(id)
const {rows, sources} = tracker
const states = [...new Set(rows.map(r => r.state))].sort()
const categories = [...new Set(rows.map(r => r.category))].sort()
const reports = rows.reduce((total, r) => total + r.report_count, 0)
const dates = new Intl.DateTimeFormat('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})
const format = date => dates.format(new Date(date))

function element(tag, text, style) {
  const node = document.createElement(tag)
  if (text) node.textContent = text
  if (style) node.className = style
  return node
}

byId('overview').textContent = `${rows.length} government actions across ${states.length} Indian states, drawn from ${reports} reports. Explore what was proposed, approved and put into use.`
states.forEach(s => byId('state').add(new Option(s)))
categories.forEach(c => byId('category').add(new Option(c)))

const totals = states.map(s => rows.filter(r => r.state === s).length)
states.forEach((state, i) => {
  const button = element('button', null, 'bar')
  const track = element('span', null, 'track')
  const fill = element('span')
  fill.style.width = 100 * totals[i] / Math.max(...totals) + '%'
  track.append(fill)
  button.append(element('span', state), track, element('b', totals[i]))
  button.onclick = () => {
    byId('state').value = byId('state').value === state ? '' : state
    render()
  }
  byId('bars').append(button)
})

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
  const state = byId('state').value
  const category = byId('category').value
  const selected = rows.filter(row => {
    if (state && row.state !== state) return false
    if (category && row.category !== category) return false
    const text = [row.title, row.state, row.summary, row.stage, row.category,
      ...sources[row.event_id].map(s => s.source + ' ' + s.headline)]
    return text.join(' ').toLowerCase().includes(query)
  })
  if (byId('order').value === 'asc') selected.reverse()
  byId('count').textContent = `${selected.length} of ${rows.length} actions`
  byId('results').replaceChildren(...selected.map(entry))
  if (!selected.length) byId('results').append(element('p', 'No matching actions. Try another term or clear the filters.', 'empty'))
  document.querySelectorAll('.bar').forEach((button, i) => button.setAttribute('aria-pressed', state === states[i]))
  byId('reset').disabled = !state && !category && !query && byId('order').value === 'desc'
}

byId('reset').onclick = () => {
  byId('query').value = ''
  document.querySelectorAll('select').forEach(s => s.selectedIndex = 0)
  render()
}
byId('about').onclick = () => byId('method').showModal()
document.querySelectorAll('select,input').forEach(field => field.oninput = render)
render()
