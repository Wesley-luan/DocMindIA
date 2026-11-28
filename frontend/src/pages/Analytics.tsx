import { useEffect, useState, useCallback } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import { getDocumentAnalytics, type SheetData, sendMessage } from '../services/chatService'
import { getDocuments } from '../services/documentService'
import type { Document } from '../types/document'
import ReactMarkdown from 'react-markdown'

interface AnalyticsData {
  sheets: SheetData[]
}

const COLORS = ['#2563eb', '#16a34a', '#ea580c', '#9333ea', '#db2777', '#0891b2', '#64748b', '#f59e0b']

function Analytics() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [documents, setDocuments] = useState<Array<{ document_id: string; filename: string; file_type?: string }>>([])
  const [selectedDocumentId, setSelectedDocumentId] = useState<string>('')
  const [analyticsData, setAnalyticsData] = useState<AnalyticsData | null>(null)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedSheet, setSelectedSheet] = useState<string>('')
  const [chartType, setChartType] = useState<'bar' | 'line' | 'scatter' | 'pie'>('bar')
  const [xAxisKey, setXAxisKey] = useState<string>('')
  const [yAxisKey, setYAxisKey] = useState<string>('')
  const [insights, setInsights] = useState<string>('')
  const [generatingInsights, setGeneratingInsights] = useState(false)

  const loadDocuments = useCallback(async () => {
    try {
      const response = await getDocuments()
      setDocuments(response.documents.map((d: Document) => ({
        document_id: d.document_id,
        filename: d.filename ?? 'Sem nome',
        file_type: d.file_type
      })))
    } catch {
      setError('Erro ao carregar documentos')
    }
  }, [])

  useEffect(() => {
    loadDocuments()
  }, [loadDocuments])

  useEffect(() => {
    const docId = searchParams.get('doc')
    if (docId && docId !== selectedDocumentId) {
      setSelectedDocumentId(docId)
    }
  }, [searchParams])

  useEffect(() => {
    if (selectedDocumentId && !analyticsData && !generating) {
      handleGenerateCharts()
    }
  }, [selectedDocumentId, analyticsData, generating])

  async function handleGenerateCharts() {
    if (!selectedDocumentId) {
      setError('Selecione um documento primeiro')
      return
    }

    setGenerating(true)
    setError(null)
    setAnalyticsData(null)
    setSelectedSheet('')
    setXAxisKey('')
    setYAxisKey('')

    try {
      const data = await getDocumentAnalytics(selectedDocumentId)
      setAnalyticsData({ sheets: data.sheets })
      if (data.sheets.length > 0) {
        const firstSheet = data.sheets[0]
        setSelectedSheet(firstSheet.sheet_name)
        // Auto-selecionar eixos: primeira coluna não-numérica como X, primeira numérica como Y
        if (firstSheet.columns.length > 0 && firstSheet.numeric_columns.length > 0) {
          const nonNumericCols = firstSheet.columns.filter(c => !firstSheet.numeric_columns.includes(c))
          setXAxisKey(nonNumericCols[0] || firstSheet.columns[0])
          setYAxisKey(firstSheet.numeric_columns[0])
        }
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Erro ao gerar gráficos'
      console.error('[Analytics] Error:', err)
      setError(message)
    } finally {
      setGenerating(false)
    }
  }

  function prepareChartData(sheet: SheetData, xKey: string, yKey: string, isPie = false) {
    const rawData = sheet.json_data
      .map(row => ({
        x: String(row[xKey] ?? ''),
        y: typeof row[yKey] === 'number' ? row[yKey] : parseFloat(String(row[yKey])) || 0,
      }))
      .filter(d => !isNaN(d.y))

    if (!isPie) return rawData

    // Para pizza: agrupar por x (somar y), filtrar positivos, ordenar, top 7 + "Outros"
    const grouped = new Map<string, number>()
    for (const d of rawData) {
      if (d.y > 0) {
        grouped.set(d.x, (grouped.get(d.x) ?? 0) + d.y)
      }
    }

    const aggregated = Array.from(grouped.entries())
      .map(([x, y]) => ({ x, y }))
      .sort((a, b) => b.y - a.y)

    const topN = 7
    const top = aggregated.slice(0, topN)
    const rest = aggregated.slice(topN)

    if (rest.length === 0) return top

    const othersSum = rest.reduce((sum, d) => sum + d.y, 0)
    return [...top, { x: 'Outros', y: othersSum }]
  }

  async function handleGenerateInsights() {
    if (!analyticsData || !selectedSheet) return

    const sheet = analyticsData.sheets.find(s => s.sheet_name === selectedSheet)
    if (!sheet) return

    setGeneratingInsights(true)
    setInsights('')

    // Prepara resumo dos dados para o LLM
    const numericCols = sheet.numeric_columns
    const statsSummary = Object.entries(sheet.stats).map(([col, stats]) =>
      `${col}: min=${stats.min?.toFixed(2)}, max=${stats.max?.toFixed(2)}, média=${stats.mean?.toFixed(2)}, soma=${stats.sum?.toFixed(2)}`
    ).join('\n')

    const sampleRows = sheet.json_data.slice(0, 10).map(r => JSON.stringify(r)).join('\n')

    const prompt = `Analise estes dados e me dê um resumo direto e natural, como se estivesse explicando para alguém.

**Aba:** ${sheet.sheet_name}
**Linhas:** ${sheet.rows}
**Colunas:** ${sheet.columns.join(', ')}
**Colunas numéricas:** ${numericCols.join(', ')}

**Estatísticas:**
${statsSummary}

**Amostra (10 primeiras linhas):**
${sampleRows}

Responda direto ao ponto:
- Resumo do que tem aqui (receitas, despesas, totais, o que sobrou)
- Tendências principais
- Anomalias se houver
- Recomendações práticas
- Alertas se algo preocupar

Sem formato robótico. Use bullets, texto natural. Se for financeiro, diga exatamente quanto entrou, quanto saiu, o que sobrou.`

    try {
      const response = await sendMessage({
        question: prompt,
        document_id: selectedDocumentId,
      })
      const analysis = response.answer
      setInsights(analysis)
      // Enviar para o chat automaticamente
      navigate(`/assistant?doc=${selectedDocumentId}&analysis=${encodeURIComponent(analysis)}`)
    } catch (err) {
      setInsights('Erro ao gerar insights: ' + (err instanceof Error ? err.message : 'Erro desconhecido'))
    } finally {
      setGeneratingInsights(false)
    }
  }

  function renderChart() {
    if (!analyticsData || !selectedSheet || !xAxisKey || !yAxisKey) return null

    const sheet = analyticsData.sheets.find(s => s.sheet_name === selectedSheet)
    if (!sheet) return null

    const data = prepareChartData(sheet, xAxisKey, yAxisKey)
    if (data.length === 0) return null

    const responsiveProps = {
      width: '100%' as const,
      height: 380,
    }

    const margin = { top: 20, right: 30, left: 60, bottom: 80 }

    const commonAxisProps = {
      tick: { fontSize: 11, fill: '#64748b' },
      axisLine: { stroke: '#cbd5e1' },
      tickLine: { stroke: '#cbd5e1' },
    }

    const gridProps = { strokeDasharray: '3 3', stroke: '#eceef4', vertical: false }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const tooltipFormatter = (value: any, name: any) =>
      value !== undefined ? [typeof value === 'number' ? value.toLocaleString('pt-BR') : String(value), name] : ['', name]

    switch (chartType) {
      case 'bar':
        return (
          <ResponsiveContainer {...responsiveProps}>
            <BarChart data={data} margin={margin}>
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="x" {...commonAxisProps} tick={{ ...commonAxisProps.tick, angle: -45, dy: 10 }} />
              <YAxis {...commonAxisProps} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#fff',
                  border: '1px solid #eceef4',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
                }}
                formatter={tooltipFormatter}
              />
              <Legend />
              <Bar dataKey="y" fill={COLORS[0]} radius={[4, 4, 0, 0]} name={yAxisKey} />
            </BarChart>
          </ResponsiveContainer>
        )

      case 'line':
        return (
          <ResponsiveContainer {...responsiveProps}>
            <LineChart data={data} margin={margin}>
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="x" {...commonAxisProps} tick={{ ...commonAxisProps.tick, angle: -45, dy: 10 }} />
              <YAxis {...commonAxisProps} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#fff',
                  border: '1px solid #eceef4',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
                }}
                formatter={tooltipFormatter}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="y"
                stroke={COLORS[0]}
                strokeWidth={2}
                dot={{ fill: COLORS[0], strokeWidth: 2, r: 4 }}
                activeDot={{ r: 6, fill: COLORS[0] }}
                name={yAxisKey}
              />
            </LineChart>
          </ResponsiveContainer>
        )

      case 'scatter':
        return (
          <ResponsiveContainer {...responsiveProps}>
            <ScatterChart data={data} margin={margin}>
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="x" {...commonAxisProps} />
              <YAxis {...commonAxisProps} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#fff',
                  border: '1px solid #eceef4',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
                }}
                formatter={tooltipFormatter}
              />
              <Legend />
              <Scatter
                name={yAxisKey}
                dataKey="y"
                fill={COLORS[0]}
                stroke={COLORS[0]}
              >
                {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
        )

      case 'pie':
        const pieData = prepareChartData(sheet, xAxisKey, yAxisKey, true)
        return (
          <ResponsiveContainer width="100%" height={380}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={120}
                paddingAngle={2}
                dataKey="y"
                nameKey="x"
                label={({ x, percent }) => `${x}: ${((percent ?? 0) * 100).toFixed(1)}%`}
                labelLine={false}
              >
                {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#fff',
                  border: '1px solid #eceef4',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
                }}
                formatter={tooltipFormatter}
              />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        )

      default:
        return null
    }
  }

  function renderSheetSelector() {
    if (!analyticsData) return null

    return (
      <div className="analytics-control">
        <label>Aba/Planilha:</label>
        <select
          value={selectedSheet}
          onChange={e => {
            const sheetName = e.target.value
            setSelectedSheet(sheetName)
            // Auto-selecionar eixos para a nova aba
            const sheet = analyticsData.sheets.find(s => s.sheet_name === sheetName)
            if (sheet && sheet.columns.length > 0 && sheet.numeric_columns.length > 0) {
              const nonNumericCols = sheet.columns.filter(c => !sheet.numeric_columns.includes(c))
              setXAxisKey(nonNumericCols[0] || sheet.columns[0])
              setYAxisKey(sheet.numeric_columns[0])
            } else {
              setXAxisKey('')
              setYAxisKey('')
            }
          }}
          className="analytics-select"
        >
          <option value="">Selecione uma aba</option>
          {analyticsData.sheets.map(sheet => (
            <option key={sheet.sheet_name} value={sheet.sheet_name}>
              {sheet.sheet_name} ({sheet.rows} linhas, {sheet.columns.length} colunas)
            </option>
          ))}
        </select>
      </div>
    )
  }

  function renderAxisSelectors() {
    if (!analyticsData || !selectedSheet) return null

    const sheet = analyticsData.sheets.find(s => s.sheet_name === selectedSheet)
    if (!sheet) return null

    const allColumns = sheet.columns
    const numericColumns = sheet.numeric_columns
    const categoricalColumns = allColumns.filter(c => !numericColumns.includes(c))

    // Para pizza, X deve ser categórico
    const xOptions = chartType === 'pie' ? categoricalColumns : allColumns

    return (
      <div className="analytics-controls-row">
        <div className="analytics-control">
          <label>Eixo X (categorias):</label>
          <select
            value={xAxisKey}
            onChange={e => setXAxisKey(e.target.value)}
            className="analytics-select"
          >
            <option value="">Selecione...</option>
            {xOptions.map(col => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>
        </div>

        <div className="analytics-control">
          <label>Eixo Y (valores numéricos):</label>
          <select
            value={yAxisKey}
            onChange={e => setYAxisKey(e.target.value)}
            className="analytics-select"
          >
            <option value="">Selecione...</option>
            {numericColumns.map(col => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>
        </div>

        <div className="analytics-control">
          <label>Tipo de gráfico:</label>
          <select
            value={chartType}
            onChange={e => {
              const newType = e.target.value as 'bar' | 'line' | 'scatter' | 'pie'
              setChartType(newType)
              // Auto-ajustar X para pizza
              if (newType === 'pie' && categoricalColumns.length > 0 && !categoricalColumns.includes(xAxisKey)) {
                setXAxisKey(categoricalColumns[0])
              }
            }}
            className="analytics-select"
          >
            <option value="bar">Barras</option>
            <option value="line">Linhas</option>
            <option value="scatter">Dispersão</option>
            <option value="pie">Pizza</option>
          </select>
        </div>
      </div>
    )
  }

  function renderDataTable() {
    if (!analyticsData || !selectedSheet) return null

    const sheet = analyticsData.sheets.find(s => s.sheet_name === selectedSheet)
    if (!sheet) return null

    return (
      <div className="data-table-section">
        <h3>Dados da Aba: {sheet.sheet_name}</h3>
        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                {sheet.columns.map(col => (
                  <th key={col}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sheet.json_data.slice(0, 50).map((row, rowIdx) => (
                <tr key={rowIdx}>
                  {sheet.columns.map(col => {
                    const value = row[col]
                    const displayValue = value === null || value === undefined
                      ? ''
                      : typeof value === 'object'
                        ? JSON.stringify(value)
                        : String(value)
                    return <td key={col}>{displayValue}</td>
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {sheet.json_data.length > 50 && (
          <p className="table-note">Mostrando 50 de {sheet.json_data.length} linhas</p>
        )}

        {Object.keys(sheet.stats).length > 0 && (
          <div className="stats-section">
            <h4>Estatísticas das Colunas Numéricas</h4>
            <div className="stats-grid">
              {Object.entries(sheet.stats).map(([col, stats]) => (
                <div key={col} className="stat-card">
                  <h5>{col}</h5>
                  <div className="stat-values">
                    <span>Mín: {stats.min?.toFixed(2)}</span>
                    <span>Máx: {stats.max?.toFixed(2)}</span>
                    <span>Média: {stats.mean?.toFixed(2)}</span>
                    <span>Soma: {stats.sum?.toFixed(2)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="analytics-page">
      <header className="page-header">
        <h1>Analytics & Gráficos</h1>
        <p>Visualize seus dados de planilhas e gere insights</p>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      <section className="analytics-section">
        <div className="document-selector">
          <label>Documento:</label>
          <select
            value={selectedDocumentId}
            onChange={e => {
              setSelectedDocumentId(e.target.value)
              setSelectedSheet('')
              setAnalyticsData(null)
              setXAxisKey('')
              setYAxisKey('')
            }}
            className="analytics-select"
            disabled={generating}
          >
            <option value="">Selecione um documento</option>
            {documents.map(doc => (
              <option key={doc.document_id} value={doc.document_id}>
                {doc.filename} {doc.file_type && `(${doc.file_type})`}
              </option>
            ))}
          </select>

          {selectedDocumentId && (
            <button
              className="generate-btn"
              onClick={handleGenerateCharts}
              disabled={generating}
            >
              {generating ? 'Gerando gráficos...' : '📊 Gerar Gráficos'}
            </button>
          )}
        </div>

        {generating && (
          <div className="analytics-loading">Gerando gráficos e analisando dados...</div>
        )}

        {selectedDocumentId && analyticsData && (
          <div className="analytics-content">
            <div className="document-info">
              <strong>Documento selecionado:</strong>{' '}
              {documents.find(d => d.document_id === selectedDocumentId)?.filename}
            </div>
            {renderSheetSelector()}
            {renderAxisSelectors()}
            <div className="chart-container">
              {renderChart()}
            </div>

            <div className="insights-section">
              <div className="insights-header">
                <h3>🤖 Insights com IA</h3>
                <button
                  className="insights-btn"
                  onClick={handleGenerateInsights}
                  disabled={generatingInsights}
                >
                  {generatingInsights ? '🔄 Analisando...' : '💡 Gerar Análise Completa'}
                </button>
              </div>
              {insights && (
                <div className="insights-content markdown-content">
                  <ReactMarkdown>{insights}</ReactMarkdown>
                </div>
              )}
            </div>

            {renderDataTable()}
          </div>
        )}

        {selectedDocumentId && !analyticsData && !generating && (
          <div className="analytics-empty">
            <div className="empty-icon">📊</div>
            <h3>Clique em "Gerar Gráficos" para analisar</h3>
            <p>Selecione o documento acima e clique no botão para gerar visualizações dos seus dados.</p>
          </div>
        )}

        {!selectedDocumentId && (
          <div className="analytics-empty">
            <div className="empty-icon">📊</div>
            <h3>Selecione um documento para começar</h3>
            <p>Faça upload de arquivos Excel (.xlsx, .xls) ou CSV na seção Documentos para visualizar seus dados aqui.</p>
          </div>
        )}
      </section>
    </div>
  )
}

export default Analytics