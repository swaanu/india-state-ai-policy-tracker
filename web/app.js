const byId = id => document.getElementById(id)
const {rows, sources, notes, stages, categories, funnel} = tracker
const states = [...new Set(rows.map(r => r.state))].sort()
const filters = ['state', 'category', 'stage']
let currentRows = rows

function countReports(items) {
  const urls = items.flatMap(row => sources[row.event_id].map(article => article.url))
  return new Set(urls).size
}

const reports = countReports(rows)
const dates = new Intl.DateTimeFormat('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'})
const format = date => dates.format(new Date(date))

function element(tag, text, style) {
  const node = document.createElement(tag)
  if (text !== null && text !== undefined && text !== '') node.textContent = text
  if (style) node.className = style
  return node
}

byId('overview').textContent = `${reports} reports cover ${rows.length} actions across ${states.length} states. Select an action to read the coverage and see why it counts.`
states.forEach(state => byId('state').add(new Option(state)))
for (const category of [...categories].sort()) {
  const n = rows.filter(row => row.category === category).length
  byId('category').add(new Option(category + ' (' + n + ')', category))
}
stages.forEach((stage, index) => {
  byId('stage').add(new Option((index + 1) + '. ' + stage, stage))
})

const totals = states.map(state => {
  const actions = rows.filter(r => r.state === state)
  const count = countReports(actions)
  return {state, reports: count, actions: actions.length}
})
const scale = Math.max(...totals.map(t => Math.max(t.reports, t.actions)))

for (const total of totals) {
  const button = element('button', null, 'bar')
  button.setAttribute('aria-label', `${total.state}, ${total.reports} reports, ${total.actions} actions`)
  const track = element('span', null, 'track')
  track.style.width = 100 * total.reports / scale + '%'
  const fill = element('span')
  fill.style.width = 100 * total.actions / total.reports + '%'
  track.append(fill)
  const chart = element('span')
  chart.append(track)
  button.append(element('span', total.state), chart, element('span', String(total.reports)), element('b', String(total.actions)))
  button.onclick = () => {
    byId('state').value = byId('state').value === total.state ? '' : total.state
    render()
  }
  byId('bars').append(button)
}

if (funnel) {
  const cards = [
    ['RSS Leads', `${funnel.rss_leads}`, `${funnel.rss_clusters} clusters (${funnel.rss_collapsed} collapsed)`],
    ['Reviewed', `${funnel.reviewed}`, `${reports} included · ${funnel.excluded} excluded`],
    ['Unique Actions', `${rows.length}`, `${states.length} states · ${rows.filter(r => r.report_count === 1).length} single-source`],
    ['Dedup Audit', `P ${funnel.dedup_precision.toFixed(2)}`, `R ${funnel.dedup_recall.toFixed(2)} on verified pairs`]
  ]
  for (const [label, value, sub] of cards) {
    const card = element('div', null, 'kpi')
    card.append(element('small', label), element('strong', value), element('span', sub))
    byId('funnel').append(card)
  }
}

function buildMatrix() {
  const table = byId('matrix')
  const thead = element('thead')
  const hr = element('tr')
  hr.append(element('th', 'Category'))
  stages.forEach(s => hr.append(element('th', s)))
  hr.append(element('th', 'Total'))
  thead.append(hr)
  const tbody = element('tbody')
  for (const cat of categories) {
    const tr = element('tr')
    tr.append(element('th', cat))
    let rowSum = 0
    for (const st of stages) {
      const n = rows.filter(r => r.category === cat && r.stage === st).length
      rowSum += n
      const td = element('td')
      if (n > 0) {
        const btn = element('button', String(n), 'cell-btn')
        btn.dataset.category = cat
        btn.dataset.stage = st
        btn.onclick = () => {
          const same = byId('category').value === cat && byId('stage').value === st
          byId('category').value = same ? '' : cat
          byId('stage').value = same ? '' : st
          render()
        }
        td.append(btn)
      } else {
        td.append(element('span', '0', 'zero'))
      }
      tr.append(td)
    }
    tr.append(element('td', String(rowSum), 'row-total'))
    tbody.append(tr)
  }
  table.append(thead, tbody)
}
buildMatrix()

function entry(row) {
  const item = element('details')
  const head = element('summary')
  const place = element('div', null, 'place')
  place.append(element('strong', row.state), element('time', format(row.date)))
  const main = element('div', null, 'action')
  main.append(element('h2', row.title), element('p', row.summary))
  const tags = element('div', null, 'tags')
  tags.append(element('span', row.category), element('span', row.stage))
  if (row.status) tags.append(element('span', row.status, 'flag'))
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

function csvCell(val) {
  const s = String(val ?? '')
  return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
}

function downloadFilteredCsv() {
  const cols = ['state', 'title', 'date', 'source', 'source_url', 'summary', 'category', 'stage_id', 'stage', 'status', 'report_count', 'event_id']
  const lines = [cols.join(',')]
  for (const row of currentRows) {
    lines.push(cols.map(c => csvCell(row[c])).join(','))
  }
  const blob = new Blob(['\ufeff' + lines.join('\n') + '\n'], {type: 'text/csv;charset=utf-8'})
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = currentRows.length === rows.length ? 'state_ai.csv' : 'state_ai_filtered.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

function render() {
  const query = byId('query').value.toLowerCase().trim()
  const active = filters.filter(key => byId(key).value)
  const selected = rows.filter(row => {
    if (active.some(key => row[key] !== byId(key).value)) return false
    const text = [row.title, row.state, row.summary, row.stage, row.category, row.status,
      ...sources[row.event_id].map(s => s.source + ' ' + s.headline)]
    return text.join(' ').toLowerCase().includes(query)
  })
  if (byId('order').value === 'asc') selected.reverse()
  currentRows = selected
  const count = countReports(selected)
  byId('count').textContent = `${selected.length} of ${rows.length} actions · ${count} report${count === 1 ? '' : 's'}`
  byId('export-label').textContent = selected.length === rows.length ? `Download CSV (${rows.length})` : `Download filtered (${selected.length})`
  byId('results').replaceChildren(...selected.map(entry))
  if (!selected.length) {
    const message = byId('category').value === 'Budget' && !rows.some(r => r.category === 'Budget')
      ? 'No standalone AI funding decision in this sample. An outlay within a policy announcement counts under Policy.'
      : 'No matching actions. Try another term or clear the filters.'
    byId('results').append(element('p', message, 'empty'))
  }
  document.querySelectorAll('.bar').forEach((button, i) => button.setAttribute('aria-pressed', byId('state').value === states[i]))
  document.querySelectorAll('.cell-btn').forEach(btn => {
    const on = byId('category').value === btn.dataset.category && byId('stage').value === btn.dataset.stage
    btn.setAttribute('aria-pressed', on)
  })
  byId('reset').disabled = !active.length && !query && byId('order').value === 'desc'
}

byId('export-csv').onclick = downloadFilteredCsv
byId('reset').onclick = () => {
  byId('query').value = ''
  document.querySelectorAll('select').forEach(s => s.selectedIndex = 0)
  render()
}
byId('about').onclick = () => byId('method').showModal()
document.querySelectorAll('select,input').forEach(field => field.oninput = render)
render()
