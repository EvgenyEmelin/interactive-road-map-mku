import { useEffect, useRef, useState } from 'react'
import { api, type AgentStructuredOutput, type AssistantSource, type IndexedDocumentInfo } from '../api/client'
import { useAppStore } from '../store'

interface Props {
  onClose: () => void
}

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  structured?: AgentStructuredOutput | null
  sources?: AssistantSource[]
}

const SAMPLE_QUESTIONS = [
  'Когда на нерегулируемом переходе устанавливается светофор Т.7?',
  'Сколько у нас на карте дорог, переходов и светофоров?',
  'Какие переходы на 4-полосных дорогах без островка безопасности?',
]

function makeSessionId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `sess-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

const WELCOME_MSG: ChatMessage = {
  id: 'welcome',
  role: 'assistant',
  text: 'Здравствуйте! Я ИИ-агент инженера ОДД. Помню ход диалога, ищу нормы в ГОСТах и ПОДД, а также могу посчитать статистику по объектам на карте.',
}

export default function AssistantModal({ onClose }: Props) {
  const selection = useAppStore(s => s.selection)
  const roads = useAppStore(s => s.roads)
  const canEdit = useAppStore(s => s.canEdit)
  const isAdmin = useAppStore(s => s.isAdmin)
  const select = useAppStore(s => s.select)
  const setFlyToTarget = useAppStore(s => s.setFlyToTarget)

  const selectedRoad = selection?.kind === 'road' ? (roads.find(r => r.id === selection.id) ?? null) : null

  const [sessionId, setSessionId] = useState<string>(() => makeSessionId())
  const [tab, setTab] = useState<'chat' | 'kb'>('chat')
  const [useRoadContext, setUseRoadContext] = useState(true)
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [statusText, setStatusText] = useState<string>('')
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME_MSG])

  const [docs, setDocs] = useState<IndexedDocumentInfo[]>([])
  const [docsLoading, setDocsLoading] = useState(false)
  const [gostTitle, setGostTitle] = useState('')
  const [gostFile, setGostFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)

  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, statusText])

  const loadDocs = async () => {
    setDocsLoading(true)
    try {
      const list = await api.assistant.listDocuments()
      setDocs(list)
    } catch {
      /* ignore */
    } finally {
      setDocsLoading(false)
    }
  }

  useEffect(() => {
    if (tab === 'kb') {
      void loadDocs()
    }
  }, [tab])

  const sendQuestion = async (rawText?: string) => {
    const q = (rawText ?? input).trim()
    if (!q || sending) return

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      text: q,
    }
    const botId = `a-${Date.now() + 1}`

    setMessages(prev => [...prev, userMsg, { id: botId, role: 'assistant', text: '' }])
    if (!rawText) setInput('')
    setSending(true)
    setStatusText('Подключаюсь к агенту…')

    try {
      const roadIdToSend = selectedRoad && useRoadContext ? selectedRoad.id : null

      await api.assistant.chatStream(
        { query: q, sessionId, roadId: roadIdToSend, topK: 5 },
        {
          onStatus: text => {
            setStatusText(text)
          },
          onToken: token => {
            setStatusText('')
            setMessages(prev => prev.map(m => (m.id === botId ? { ...m, text: m.text + token } : m)))
          },
          onDone: res => {
            setStatusText('')
            setMessages(prev =>
              prev.map(m =>
                m.id === botId ?
                  {
                    ...m,
                    text: res.answer || m.text,
                    structured: res.structured,
                    sources: res.sources,
                  }
                : m
              )
            )
          },
          onError: errMsg => {
            setStatusText('')
            setMessages(prev => prev.map(m => (m.id === botId ? { ...m, text: `Ошибка: ${errMsg}` } : m)))
          },
        }
      )
    } catch (e) {
      setStatusText('')
      setMessages(prev =>
        prev.map(m =>
          m.id === botId ?
            {
              ...m,
              text: `Не удалось получить ответ: ${e instanceof Error ? e.message : String(e)}`,
            }
          : m
        )
      )
    } finally {
      setSending(false)
      setStatusText('')
    }
  }

  const handleClearChat = async () => {
    try {
      await api.assistant.clearSession(sessionId)
    } catch {
      /* ignore */
    }
    setSessionId(makeSessionId())
    setMessages([WELCOME_MSG])
  }

  const handleJumpToRoad = (roadId: string) => {
    const road = roads.find(r => r.id === roadId)
    if (!road) return
    select({ kind: 'road', id: road.id })
    const coords = road.geometry.coordinates
    if (coords.length > 0) {
      const mid = coords[Math.floor(coords.length / 2)]
      setFlyToTarget({ lon: mid[0], lat: mid[1], zoom: 16, ts: Date.now() })
    }
    onClose()
  }

  const handleUploadGost = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!gostFile || uploading) return
    setUploading(true)
    try {
      const res = await api.assistant.uploadGost(gostFile, gostTitle || gostFile.name)
      alert(`Документ «${res.title}» проиндексирован (${res.chunks_count} фрагментов).`)
      setGostTitle('')
      setGostFile(null)
      await loadDocs()
    } catch (err) {
      alert(`Ошибка загрузки ГОСТ: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setUploading(false)
    }
  }

  const handleDeleteDoc = async (docId: string, title: string) => {
    if (!confirm(`Удалить «${title}» из базы знаний ассистента?`)) return
    try {
      await api.assistant.deleteDocument(docId)
      await loadDocs()
    } catch (err) {
      alert(`Ошибка удаления: ${err instanceof Error ? err.message : String(err)}`)
    }
  }

  return (
    <div className='viewer-modal-backdrop' onClick={onClose}>
      <div className='viewer-modal-card ai-modal-card' onClick={e => e.stopPropagation()}>
        <button type='button' className='viewer-modal-close' title='Закрыть' onClick={onClose}>
          ✕
        </button>

        <div className='ai-modal-header'>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h2 style={{ margin: 0, fontSize: '17px' }}>🤖 ИИ-агент ОДД (GigaChat)</h2>
          </div>

          <div className='ai-tabs'>
            <button
              type='button'
              className={tab === 'chat' ? 'tool active' : 'tool ghost'}
              onClick={() => setTab('chat')}
            >
              Чат
            </button>
            <button type='button' className={tab === 'kb' ? 'tool active' : 'tool ghost'} onClick={() => setTab('kb')}>
              База знаний ({docs.length || 'ГОСТ / ПОДД'})
            </button>
            {tab === 'chat' && messages.length > 1 && (
              <button
                type='button'
                className='tool ghost'
                onClick={() => void handleClearChat()}
                title='Очистить историю и память диалога'
              >
                Очистить
              </button>
            )}
          </div>
        </div>

        {tab === 'chat' ?
          <div className='ai-chat-body'>
            {selectedRoad && (
              <div className='ai-context-bar'>
                <label className='check' style={{ margin: 0 }}>
                  <input type='checkbox' checked={useRoadContext} onChange={e => setUseRoadContext(e.target.checked)} />
                  Учитывать выбранную улицу: <strong>{selectedRoad.name}</strong>
                </label>
              </div>
            )}

            <div className='ai-messages'>
              {messages.map((m, idx) => {
                const isLastBotStreaming = sending && m.role === 'assistant' && idx === messages.length - 1

                return (
                  <div key={m.id} className={m.role === 'user' ? 'ai-msg ai-msg-user' : 'ai-msg ai-msg-bot'}>
                    {isLastBotStreaming && statusText && (
                      <div
                        style={{
                          fontSize: '12px',
                          color: 'var(--primary)',
                          fontWeight: 500,
                          marginBottom: m.text ? '6px' : 0,
                        }}
                      >
                        ⏳ {statusText}
                      </div>
                    )}

                    {m.text && <div className='ai-msg-text'>{m.text}</div>}

                    {m.structured && (
                      <div className='ai-structured'>
                        {m.structured.norm_references.length > 0 && (
                          <div className='ai-struct-block'>
                            <div className='ai-struct-title'>⚖️ Нормативная база</div>
                            <ul>
                              {m.structured.norm_references.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {m.structured.findings.length > 0 && (
                          <div className='ai-struct-block'>
                            <div className='ai-struct-title'>📊 Ключевые факты</div>
                            <ul>
                              {m.structured.findings.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {m.structured.recommendations.length > 0 && (
                          <div className='ai-struct-block'>
                            <div className='ai-struct-title'>✅ Рекомендации ОДД</div>
                            <ul>
                              {m.structured.recommendations.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}

                    {m.sources && m.sources.length > 0 && (
                      <div className='ai-sources'>
                        <div className='ai-sources-label'>Источники:</div>
                        {m.sources.map((src, sIdx) => (
                          <div key={`${src.document_id}-${src.chunk_index}-${sIdx}`} className='ai-source-chip'>
                            <div className='ai-source-head'>
                              <span>
                                {src.source_type === 'gost' ? '📘' : '📄'} <strong>{src.title}</strong> · стр.{' '}
                                {src.page_num} ({Math.round(src.score * 100)}%)
                              </span>
                              {src.road_id && (
                                <button
                                  type='button'
                                  className='ai-jump-btn'
                                  onClick={() => src.road_id && handleJumpToRoad(src.road_id)}
                                >
                                  На карту →
                                </button>
                              )}
                            </div>
                            <div className='ai-source-snippet'>«{src.content}…»</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}

              <div ref={bottomRef} />
            </div>

            {messages.length <= 1 && (
              <div className='ai-presets'>
                {SAMPLE_QUESTIONS.map(q => (
                  <button
                    key={q}
                    type='button'
                    className='ai-preset-btn'
                    onClick={() => void sendQuestion(q)}
                    disabled={sending}
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}

            <form
              className='ai-input-row'
              onSubmit={e => {
                e.preventDefault()
                void sendQuestion()
              }}
            >
              <input
                className='ai-input'
                placeholder='Спросите по ГОСТ, объектам карты или продолжите диалог…'
                value={input}
                onChange={e => setInput(e.target.value)}
                disabled={sending}
              />
              <button type='submit' className='primary' disabled={sending || !input.trim()}>
                {sending ? 'Думаю…' : 'Спросить'}
              </button>
            </form>
          </div>
        : <div className='ai-kb-body'>
            {canEdit && (
              <form className='ai-upload-card' onSubmit={handleUploadGost}>
                <h3>Загрузить нормативный документ (ГОСТ, ОДМ, СП в PDF)</h3>

                <div className='row' style={{ marginTop: '8px' }}>
                  <input
                    placeholder='Название (например: ГОСТ Р 52766-2007)'
                    value={gostTitle}
                    onChange={e => setGostTitle(e.target.value)}
                  />
                  <input
                    type='file'
                    accept='application/pdf,.pdf'
                    onChange={e => setGostFile(e.target.files?.[0] ?? null)}
                    required
                  />
                </div>

                <div style={{ marginTop: '8px' }}>
                  <button type='submit' className='primary' disabled={!gostFile || uploading}>
                    {uploading ? 'Индексация PDF (подождите)…' : 'Загрузить и проиндексировать'}
                  </button>
                </div>
              </form>
            )}

            <h3 style={{ marginTop: '16px' }}>Проиндексированные документы в векторной базе</h3>

            {docsLoading ?
              <div className='muted'>Загрузка списка…</div>
            : docs.length === 0 ?
              <div className='muted'>Документы ещё не загружены.</div>
            : <div className='ai-docs-list'>
                {docs.map(d => (
                  <div key={d.document_id} className='ai-doc-row'>
                    <div style={{ fontWeight: 600, fontSize: '13px' }}>
                      {d.source_type === 'gost' ? '📘' : '📄'} {d.title}
                    </div>
                    <div className='muted' style={{ fontSize: '11px' }}>
                      Тип: {d.source_type === 'gost' ? 'Норматив (ГОСТ)' : 'Документ дороги'} · Фрагментов:{' '}
                      {d.chunks_count}
                    </div>
                    {isAdmin && (
                      <button
                        type='button'
                        className='danger'
                        onClick={() => void handleDeleteDoc(d.document_id, d.title)}
                      >
                        Удалить
                      </button>
                    )}
                  </div>
                ))}
              </div>
            }
          </div>
        }
      </div>
    </div>
  )
}
