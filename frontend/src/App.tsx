import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import portrait from './assets/maya-portrait.png'

const paths = {
  chat: 'M20.5 11.5a8.5 8.5 0 0 1-8.5 8.5 9 9 0 0 1-3.7-.8L4 20l1-3.9a8.5 8.5 0 1 1 15.5-4.6Z M8.5 11.5h7 M8.5 14.5h4',
  arrow: 'M4 12h15m-6-6 6 6-6 6',
  clock: 'M12 8v4l2.5 2 M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  shield: 'M12 22s7-3.5 7-10V5l-7-3-7 3v7c0 6.5 7 10 7 10Z m-3-10 2 2 4-4',
  clip: 'm21 11-8.2 8.2a5 5 0 0 1-7.1-7.1l9.1-9.1a3.3 3.3 0 1 1 4.7 4.7l-9.1 9.1a1.7 1.7 0 0 1-2.4-2.4l8.3-8.3',
  send: 'm22 2-7 20-4-9-9-4 20-7Z M22 2 11 13',
  leave: 'M10 17l5-5-5-5m5 5H3m9-8h6a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-6',
  close: 'm6 6 12 12M6 18 18 6',
  file: 'M13 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10Zm0 0v7h7M8 14h8m-8 3h6',
}

function Icon({ name, size = 20 }: { name: keyof typeof paths; size?: number }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>
}

function Avatar({ large = false }: { large?: boolean }) {
  const [failed, setFailed] = useState(false)
  return (
    <div className={`relative grid shrink-0 place-items-center overflow-hidden bg-[#e6dcff] font-display font-extrabold text-brand ${large ? 'h-55 w-50 rounded-[20px] text-4xl' : 'size-11 rounded-full text-sm'}`}>
      {failed ? 'MS' : <img src={portrait} alt={large ? 'Maya Solis' : ''} onError={() => setFailed(true)} className={`size-full object-cover ${large ? 'object-[center_30%]' : 'object-[center_27%] scale-[1.25]'}`} />}
    </div>
  )
}

function ProfilePanel() {
  return (
    <aside className="relative isolate flex min-h-109.5 flex-col items-center justify-center overflow-hidden bg-[#241544] px-5 py-9 text-white sm:min-h-130 lg:min-h-140.5" aria-label="Meet your support specialist">
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_60%_50%,#513584_0%,#2e1c55_51%,#231541_85%)]" />
      <svg aria-hidden="true" viewBox="0 0 440 562" preserveAspectRatio="xMidYMid slice" className="pointer-events-none absolute inset-0 -z-10 size-full">
        <defs>
          <pattern id="profile-grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#c6a8ff" strokeOpacity=".14" /></pattern>
          <radialGradient id="grid-fade"><stop offset="0" stopColor="white" /><stop offset="1" stopColor="white" stopOpacity="0" /></radialGradient>
          <mask id="grid-mask"><ellipse cx="220" cy="275" rx="290" ry="340" fill="url(#grid-fade)" /></mask>
        </defs>
        <path d="M0 0h440v562H0z" fill="url(#profile-grid)" mask="url(#grid-mask)" />
        <g transform="rotate(-32 220 274)" fill="none" stroke="#bca3fe" strokeOpacity=".27">
          <ellipse cx="220" cy="274" rx="267" ry="107" /><ellipse cx="220" cy="274" rx="299" ry="138" /><ellipse cx="220" cy="274" rx="334" ry="170" />
        </g>
        <g fill="#d1b9ff">
          <path d="M353 116q1.5 10.5 11 12-9.5 1.5-11 12-1.5-10.5-11-12 9.5-1.5 11-12Z" />
          <path d="M75 339q1.5 7 8 8-6.5 1-8 8-1.5-7-8-8 6.5-1 8-8Z" />
          <circle cx="82" cy="160" r="3" /><circle cx="370" cy="363" r="3.5" /><circle cx="385" cy="236" r="2" /><circle cx="123" cy="404" r="2" />
        </g>
      </svg>
      <div className="mb-6 rounded-full border border-[#7962a6] bg-[#352054] px-3.5 py-1.5 text-xs font-bold tracking-[.13em] text-[#eadfff] uppercase">Your support specialist</div>
      <div className="relative rounded-[27px] border border-[#8a73b7] bg-[#674e93]/65 p-1.5 shadow-[0_22px_45px_#140d2d80]">
        <Avatar large />
        <div className="absolute -bottom-3 left-1/2 flex -translate-x-1/2 items-center gap-2 whitespace-nowrap rounded-full bg-[#e3f8ec] px-3 py-1.5 text-xs font-bold text-[#175938] shadow-md">
          <span className="size-2 rounded-full bg-[#258450]" /> Available in demo
        </div>
      </div>
      <p className="mt-8 font-display text-[26px] font-extrabold tracking-[-.04em]">Maya Solis</p>
      <p className="mt-1 text-sm text-[#e0d2f6]">Customer Support Specialist</p>
    </aside>
  )
}

type Message = { id: number; from: 'support' | 'you'; text: string; time: Date; file?: File }
type ChatHistoryItem = { role: 'user' | 'assistant'; content: string }
const topics = ['Matches played today', 'Premier League matches today', 'Odds for a match']
const clock = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' })
const day = new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' })
const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/chat'

type ChatResponse = { reply: string }

function formatReply(text: string) {
  return text
    .replace(/\*{1,2}([^*\n]+)\*{1,2}/g, '$1')
    .replace(/\*/g, '')
    .replace(/^\s{0,3}#{1,6}\s+/gm, '')
    .replace(/^\s*(?:[-+•]\s+|\d+[.)]\s+)/gm, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

async function requestReply(message: string, history: ChatHistoryItem[], signal: AbortSignal) {
  const response = await fetch(apiUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      history,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    }),
    signal,
  })
  const data: unknown = await response.json()

  if (!response.ok) {
    const detail = data && typeof data === 'object' && 'detail' in data
      ? String(data.detail)
      : `The backend returned status ${response.status}.`
    throw new Error(detail)
  }
  if (!data || typeof data !== 'object' || !('reply' in data) || typeof data.reply !== 'string') {
    throw new Error('The backend returned an invalid response.')
  }
  return (data as ChatResponse).reply
}

export default function App() {
  const [active, setActive] = useState(false)
  const [ended, setEnded] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [file, setFile] = useState<File>()
  const [pending, setPending] = useState(0)
  const nextId = useRef(0)
  const requests = useRef<Set<AbortController>>(new Set())
  const input = useRef<HTMLInputElement>(null)
  const composer = useRef<HTMLTextAreaElement>(null)
  const joinButton = useRef<HTMLButtonElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const jobs = requests.current
    return () => {
      jobs.forEach((controller) => controller.abort())
      jobs.clear()
    }
  }, [])

  useEffect(() => {
    if (active) composer.current?.focus({ preventScroll: true })
    else if (ended) joinButton.current?.focus({ preventScroll: true })
  }, [active, ended])

  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages, pending])

  function join() {
    setMessages([{ id: nextId.current++, from: 'support', text: "Hi! I’m Maya. Thanks for reaching out. What can I help you with today?", time: new Date() }])
    setActive(true)
  }

  async function send(text: string, attachment?: File) {
    const clean = text.trim()
    if (!clean && !attachment) return
    const message: Message = { id: nextId.current++, from: 'you', text: clean, time: new Date(), file: attachment }
    setMessages((current) => [...current, message])
    setDraft('')
    setFile(undefined)
    setPending((current) => current + 1)
    composer.current?.focus({ preventScroll: true })

    if (!clean) {
      const response: Message = {
        id: nextId.current++,
        from: 'support',
        text: "I see the attachment in your chat. This backend currently accepts text messages only.",
        time: new Date(),
      }
      setMessages((current) => [...current, response])
      setPending((current) => Math.max(0, current - 1))
      return
    }

    const controller = new AbortController()
    requests.current.add(controller)
    try {
      const history = messages
        .slice(-20)
        .filter((item) => item.text.trim())
        .map((item): ChatHistoryItem => ({
          role: item.from === 'you' ? 'user' : 'assistant',
          content: item.text,
        }))
      const reply = formatReply(await requestReply(clean, history, controller.signal))
      const response: Message = { id: nextId.current++, from: 'support', text: reply, time: new Date() }
      setMessages((current) => [...current, response])
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      const detail = error instanceof Error ? error.message : 'An unexpected error occurred.'
      const response: Message = {
        id: nextId.current++,
        from: 'support',
        text: `Sorry, I couldn't reach the support backend. ${detail}`,
        time: new Date(),
      }
      setMessages((current) => [...current, response])
    } finally {
      requests.current.delete(controller)
      setPending((current) => Math.max(0, current - 1))
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    send(draft, file)
  }

  function leave() {
    dialog.current?.close()
    requests.current.forEach((controller) => controller.abort())
    requests.current.clear()
    setPending(0)
    setMessages([])
    setDraft('')
    setFile(undefined)
    setEnded(true)
    setActive(false)
  }

  return (
    <div className="flex min-h-dvh flex-col bg-[radial-gradient(ellipse_at_76%_43%,#eee7fb_0%,transparent_57%)]">
      <header className="border-b border-[#e8e2f0] bg-[#fcfaff]">
        <div className="mx-auto flex min-h-18 max-w-330 items-center justify-between gap-3 px-5 sm:px-10">
          <div className="flex items-center gap-2.5 font-display text-[23px] leading-none font-extrabold tracking-[-.06em]">
            <svg aria-hidden="true" width="36" height="36" viewBox="0 0 36 36" className="shrink-0">
              <rect width="36" height="36" rx="11" className="fill-brand" />
              <path fill="#fff" d="M10.5 9.5h14.3a2 2 0 0 1 1.5 3.3L15.7 24.5H9.3l9.8-10.8h-8.6a2.1 2.1 0 1 1 0-4.2Z" />
              <path fill="#d9c8ff" d="M20 22h5.5a2.1 2.1 0 0 1 0 4.2h-8.2l-4.2 3.2v-3.2h3.1L20 22Z" />
            </svg>
            Zendek
          </div>
          <span className="flex items-center gap-2 rounded-full border border-[#e7def4] bg-[#f5f0fc] px-3 py-1.5 text-xs font-bold text-[#563e7b]"><span className="size-1.5 rounded-full bg-[#7950ce]" /> Support preview</span>
        </div>
      </header>

      <main className={`mx-auto flex w-full flex-1 flex-col justify-center px-4 py-9 sm:px-8 sm:py-12 lg:py-14 ${active ? 'max-w-[800px]' : 'max-w-[1140px]'}`}>
        <div className={`grid overflow-hidden rounded-[26px] border border-[#e9e0f4] bg-white shadow-[0_28px_68px_-34px_#50348855,0_4px_14px_#49345d0a] ${active ? 'grid-cols-1' : 'lg:grid-cols-[1.34fr_1fr]'}`}>
          {!active ? (
            <section aria-labelledby="welcome-title" className="flex min-h-[460px] flex-col justify-center px-6 py-10 sm:min-h-[500px] sm:px-12 lg:px-[58px]">
              <div className="mb-6 flex w-fit items-center gap-2 rounded-full bg-[#f1eaff] px-3 py-1.5 text-xs font-bold tracking-[.12em] text-[#5936a8] uppercase">
                <Icon name="chat" size={15} /> Support desk
              </div>
              <h1 id="welcome-title" className="font-display text-[clamp(2.4rem,6vw,3.65rem)] leading-[1.09] font-extrabold tracking-[-.065em]">
                {ended ? 'You’ve left the chat.' : 'Hi there.'}
                <span className="mt-1 block text-brand">{ended ? 'Need anything else?' : 'How can we help?'}</span>
              </h1>
              <p className="mt-5 max-w-[370px] text-base leading-7 text-muted">{ended ? 'Your previous conversation has ended. You can start a new chat with Maya whenever you’re ready.' : 'Have a question or need a hand? Start a conversation with Maya from customer support.'}</p>
              <button ref={joinButton} onClick={join} className="mt-7 flex min-h-13 w-fit items-center gap-4 rounded-xl bg-brand px-5 text-[15px] font-bold text-white shadow-[0_7px_16px_#5936c437] transition-colors hover:bg-[#4825b0]">
                <Icon name="chat" size={19} /> {ended ? 'Join a new chat' : 'Start a chat'} <Icon name="arrow" size={18} />
              </button>
              <div className="mt-8 flex items-center gap-2.5 border-t border-line pt-5 text-sm text-muted">
                <span className="text-brand"><Icon name="clock" size={17} /></span> Try a chat with AI-powered replies.
              </div>
            </section>
          ) : (
            <section aria-labelledby="chat-title" className="flex h-[min(680px,calc(100dvh-100px))] min-h-[440px] flex-col lg:h-[562px]">
              <div className="flex items-center justify-between gap-2 border-b border-line px-3 py-3 sm:px-6">
                <div className="flex min-w-0 items-center gap-2.5">
                  <Avatar />
                  <div><h1 id="chat-title" className="font-display text-base font-extrabold">Maya Solis</h1><p className="text-sm text-muted">Customer Support Specialist</p></div>
                </div>
                <button onClick={() => dialog.current?.showModal()} className="flex min-h-11 shrink-0 items-center gap-1.5 rounded-lg px-2 text-sm font-bold text-brand hover:bg-[#f2ebfc]"><Icon name="leave" size={17} /> Leave chat</button>
              </div>
              <div ref={log} role="log" aria-label="Conversation with Maya" aria-live="polite" className="min-h-0 flex-1 space-y-5 overflow-y-auto bg-[#faf8fd] px-3 py-5 sm:px-6">
                <div className="text-center text-sm font-medium text-muted">{messages[0] && `${day.format(messages[0].time)} · Chat started`}</div>
                {messages.map((message) => (
                  <div key={message.id} className={`flex items-end gap-2 ${message.from === 'you' ? 'justify-end' : ''}`}>
                    {message.from === 'support' && <Avatar />}
                    <div className={`min-w-0 max-w-[82%] ${message.from === 'you' ? 'text-right' : ''}`}>
                      <div className={`space-y-1 rounded-2xl px-3.5 py-2.5 text-left text-sm leading-6 [overflow-wrap:anywhere] ${message.from === 'you' ? 'rounded-br-sm bg-brand text-white' : 'rounded-bl-sm border border-[#e8def6] bg-[#f0eafa]'}`}>
                        {message.text && <p className="whitespace-pre-wrap">{message.text}</p>}
                        {message.file && <div className="flex items-start gap-2"><span className="mt-0.5 shrink-0"><Icon name="file" size={17} /></span><span className="min-w-0">{message.file.name}</span></div>}
                      </div>
                      <p className="mt-1 text-xs text-muted">{message.from === 'you' ? 'You' : 'Maya'} · {clock.format(message.time)}</p>
                    </div>
                  </div>
                ))}
                {pending > 0 && <p className="pl-1 text-sm text-muted">Maya is typing…</p>}
                {messages.length === 1 && <div aria-label="Suggested replies" className="flex flex-wrap gap-1.5">{topics.map((topic) => <button key={topic} type="button" onClick={() => send(topic, file)} className="min-h-11 rounded-full border border-[#dcd0ee] bg-white px-3 text-sm font-bold text-brand hover:bg-[#f0eafa]">{topic}</button>)}</div>}
              </div>
              <form onSubmit={submit} className="border-t border-line px-3 py-3 sm:px-6">
                {file && (
                  <div className="mb-2 flex max-w-full items-center gap-2 rounded-lg bg-[#f2ecfa] pl-3 text-sm text-ink">
                    <span className="shrink-0"><Icon name="file" size={17} /></span><span className="min-w-0 flex-1 truncate" title={file.name}>{file.name}</span>
                    <button type="button" aria-label="Remove attachment" onClick={() => { setFile(undefined); composer.current?.focus() }} className="grid size-11 shrink-0 place-items-center rounded-lg text-brand hover:bg-[#e7daf7]"><Icon name="close" size={17} /></button>
                  </div>
                )}
                <div className="flex items-center gap-1 rounded-xl border border-[#ded5ea] bg-[#fcfaff] p-1.5">
                  <input ref={input} type="file" hidden onChange={(event) => { const selected = event.currentTarget.files?.[0]; if (selected) setFile(selected); event.currentTarget.value = '' }} />
                  <button type="button" aria-label="Attach a file" title="Attach a file" onClick={() => input.current?.click()} className="grid size-11 shrink-0 place-items-center rounded-lg text-brand hover:bg-[#f0eafa]"><Icon name="clip" size={19} /></button>
                  <textarea ref={composer} aria-label="Message" placeholder="Write a message…" rows={1} value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); send(draft, file) } }} className="min-h-11 min-w-0 flex-1 resize-none rounded-md px-1 py-3 text-sm leading-5 placeholder:text-muted" />
                  <button type="submit" aria-label="Send message" title="Send message" disabled={!draft.trim() && !file} className="grid size-11 shrink-0 place-items-center rounded-lg bg-brand text-white enabled:hover:bg-[#4825b0] disabled:bg-[#e9e0f8] disabled:text-[#665080]"><Icon name="send" size={18} /></button>
                </div>
                <p className="mt-2 text-sm text-muted">Enter to send · Shift + Enter for a new line</p>
              </form>
            </section>
          )}
          {!active && <ProfilePanel />}
        </div>
        {!active && (
          <footer className="mt-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-2 px-0.5 text-sm text-muted">
            <span className="inline-flex items-center gap-2"><Icon name="shield" size={17} /> Messages are sent to the Zendek backend. Files stay in this tab.</span>
            <span className="font-semibold">Zendek Support</span>
          </footer>
        )}
      </main>

      <dialog ref={dialog} aria-labelledby="leave-title" aria-describedby="leave-description" className="m-auto w-[calc(100%-2rem)] max-w-[420px] rounded-2xl border border-line bg-white p-6 text-ink shadow-2xl backdrop:bg-[#201332]/60">
        <h2 id="leave-title" className="font-display text-2xl font-extrabold">Leave this chat?</h2>
        <p id="leave-description" className="mt-2 text-base leading-6 text-muted">This conversation and its attachments will be cleared. You can start a new chat from the support desk.</p>
        <div className="mt-6 flex flex-wrap justify-end gap-2">
          <button autoFocus onClick={() => dialog.current?.close()} className="min-h-11 rounded-lg border border-line px-3 text-sm font-bold hover:bg-[#f6f0fc]">Stay in chat</button>
          <button onClick={leave} className="min-h-11 rounded-lg bg-brand px-3 text-sm font-bold text-white hover:bg-[#4825b0]">Leave chat</button>
        </div>
      </dialog>
    </div>
  )
}
