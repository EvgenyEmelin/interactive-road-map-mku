import { useCallback, useEffect, useRef, useState } from 'react'
import { api, type AssistantSource, type IndexedDocumentInfo } from '../api/client'
import { useAppStore } from '../store'

interface Props {
  onClose: () => void
}

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  sources?: AssistantSource[]
}

const SAMPLE_QUESTIONS = [
  'Когда на нерегулируемом переходе устанавливается светофор Т.7?',
  'Какие требования ГОСТ к островку безопасности на 4-полосной дороге?',
  'Что предусмотрено в ПОДД по текущей выбранной улице?',
]

const makeId = (prefix: string): string => {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `${prefix}-${crypto.randomUUID()}`
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

export default function AssistantModal({ onClose }: Props) {
  const selection = useAppStore(s => s.selection)
  const roads = useAppStore(s => s.roads)
  const canEdit = useAppStore(s => s.canEdit)
  const isAdmin = useAppStore(s => s.isAdmin)
  const select = useAppStore(s => s.select)
  const setFlyToTarget = useAppStore(s => s.setFlyToTarget)

  const selectedRoad = selection?.kind === 'road' ? (roads.find(r => r.id === selection.id) ?? null) : null

  const [tab, setTab] = useState<'chat' | 'kb'>('chat')
  const [useRoadContext, setUseRoadContext] = useState(true)
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      role: 'assistant',
      text: 'Здравствуйте! Я ИИ-помощник инженера ОДД. Задайте вопрос по ГОСТам (Р 52289, Р 52766 и др.) или по загруженным ПОДД улиц.',
    },
  ])

  const [docs, setDocs] = useState<IndexedDocumentInfo[]>([])
  const [docsLoading, setDocsLoading] = useState(false)
  const [gostTitle, setGostTitle] = useState('')
  const [gostFile, setGostFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)

  const bottomRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }

    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const loadDocs = useCallback(async () => {
    setDocsLoading(true)

    try {
      const list = await api.assistant.listDocuments()
      setDocs(list)
    } catch {
      /* ignore */
    } finally {
      setDocsLoading(false)
    }
  }, [])

  useEffect(() => {
    if (tab === 'kb') {
      void loadDocs()
    }
  }, [tab, loadDocs])

  const sendQuestion = async (rawText?: string) => {
    const q = (rawText ?? input).trim()
    if (!q || sending) return

    const userMsg: ChatMessage = {
      id: makeId('u'),
      role: 'user',
      text: q,
    }

    setMessages(prev => [...prev, userMsg])
    if (!rawText) setInput('')
    setSending(true)

    try {
      const roadIdToSend = selectedRoad && useRoadContext ? selectedRoad.id : undefined
      const res = await api.assistant.chat(q, roadIdToSend, 5)

      setMessages(prev => [
        ...prev,
        {
          id: makeId('a'),
          role: 'assistant',
          text: res.answer,
          sources: res.sources,
        },
      ])
    } catch (e) {
      setMessages(prev => [
        ...prev,
        {
          id: makeId('err'),
          role: 'assistant',
          text: `Не удалось получить ответ: ${e instanceof Error ? e.message : String(e)}`,
        },
      ])
    } finally {
      setSending(false)
    }
  }

  const handleJumpToRoad = (roadId: string) => {
    const road = roads.find(r => r.id === roadId)
    if (!road) return

    select({ kind: 'road', id: road.id })

    const coords = road.geometry.coordinates
    if (coords.length > 0) {
      const mid = coords[Math.floor(coords.length / 2)]
      if (mid) {
        setFlyToTarget({
          lon: mid[0],
          lat: mid[1],
          zoom: 16,
          ts: Date.now(),
        })
      }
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
      if (fileInputRef.current) fileInputRef.current.value = ''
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

  const renderDocsList = () => {
    if (docsLoading) {
      return <div className='muted'>Загрузка списка…</div>
    }

    if (docs.length === 0) {
      return <div className='muted'>Документы ещё не загружены.</div>
    }

    return (
      <div className='ai-docs-list'>
        {docs.map(d => (
          <div key={d.document_id} className='ai-doc-row'>
            <div style={{ fontWeight: 600, fontSize: '13px' }}>
              {d.source_type === 'gost' ? '📘' : '📄'} {d.title}
            </div>

            <div className='muted' style={{ fontSize: '11px' }}>
              Тип: {d.source_type === 'gost' ? 'Норматив (ГОСТ)' : 'Документ дороги'} · Фрагментов: {d.chunks_count}
            </div>

            {isAdmin && (
              <button type='button' className='danger' onClick={() => void handleDeleteDoc(d.document_id, d.title)}>
                Удалить
              </button>
            )}
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className='viewer-modal-backdrop' onClick={onClose}>
      <div className='viewer-modal-card ai-modal-card' onClick={e => e.stopPropagation()}>
        <button type='button' className='viewer-modal-close' title='Закрыть' onClick={onClose}>
          ✕
        </button>

        <div className='ai-modal-header'>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h2 style={{ margin: 0, fontSize: '17px' }}>🤖 ИИ-помощник ОДД (GigaChat RAG)</h2>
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
              {messages.map(m => (
                <div key={m.id} className={m.role === 'user' ? 'ai-msg ai-msg-user' : 'ai-msg ai-msg-bot'}>
                  <div className='ai-msg-text'>{m.text}</div>

                  {m.sources && m.sources.length > 0 && (
                    <div className='ai-sources'>
                      <div className='ai-sources-label'>Источники:</div>

                      {m.sources.map(src => (
                        <div key={`${src.document_id}-${src.chunk_index}`} className='ai-source-chip'>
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
              ))}

              {sending && (
                <div className='ai-msg ai-msg-bot'>
                  <div className='ai-msg-text' style={{ color: 'var(--muted)' }}>
                    Ищу в ГОСТах и документах, формирую ответ…
                  </div>
                </div>
              )}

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
                placeholder='Задайте вопрос по ГОСТ или документам улицы…'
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
                    ref={fileInputRef}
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

            {renderDocsList()}
          </div>
        }
      </div>
    </div>
  )
}
