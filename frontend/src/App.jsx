import { Component, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ApiError, api } from './api.js'

const navItems = [
  { id: 'home', label: 'Overview', icon: 'grid' },
  { id: 'library', label: 'My library', icon: 'book' },
  { id: 'assistant', label: 'AI assistant', icon: 'spark' },
  { id: 'quiz', label: 'Practice quiz', icon: 'check' },
]

function Icon({ name, size = 20, stroke = 1.8 }) {
  const common = { width: size, height: size, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: stroke, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true }
  const paths = {
    grid: <><rect x="3.5" y="3.5" width="7" height="7" rx="2"/><rect x="13.5" y="3.5" width="7" height="7" rx="2"/><rect x="3.5" y="13.5" width="7" height="7" rx="2"/><rect x="13.5" y="13.5" width="7" height="7" rx="2"/></>,
    book: <><path d="M5 4.5h11a3 3 0 0 1 3 3v12H8a3 3 0 0 1-3-3z"/><path d="M8 19.5a3 3 0 0 1 0-6h11M9 8h6"/></>,
    spark: <><path d="m12 3 1.65 5.35L19 10l-5.35 1.65L12 17l-1.65-5.35L5 10l5.35-1.65z"/><path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9z"/></>,
    check: <><path d="M8 4h8l4 4v11a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M8 4v5h8V4M8 15l2.5 2.5L16 12"/></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6"/></>,
    upload: <><path d="M12 16V4m-4 4 4-4 4 4"/><path d="M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/></>,
    file: <><path d="M13 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10z"/><path d="M13 3v7h7M8 15h8M8 18h5"/></>,
    chat: <><path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l1.8-3.2A7.5 7.5 0 1 1 20 11.5z"/><path d="M9 11h.01M12.5 11h.01M16 11h.01"/></>,
    clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3"/><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6"/></>,
    trash: <><path d="M4 7h16M10 11v6M14 11v6M5 7l1 14h12l1-14M9 7V4h6v3"/></>,
    close: <><path d="m6 6 12 12M18 6 6 18"/></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
    checkCircle: <><circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3"/></>,
    sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></>,
  }
  return <svg {...common}>{paths[name] || paths.spark}</svg>
}

function Brand({ compact = false }) {
  return <div className={`brand-lockup ${compact ? 'brand-lockup-compact' : ''}`}>
    <div className="brand-mark"><Icon name="spark" size={19} stroke={2} /></div>
    <span>study<span className="brand-accent">pilot</span></span>
  </div>
}

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = mode === 'login' ? await api.login(email, password) : await api.register(email, password)
      onAuthenticated(result.user)
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
    }
  }

  return <main className="auth-layout">
    <section className="auth-story">
      <Brand />
      <div className="auth-story-copy">
        <div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> A calmer way to study</div>
        <h1>Your notes,<br />made <em>understandable.</em></h1>
        <p>Bring your course materials together. Ask questions, get grounded answers, and practice what you’re learning.</p>
        <div className="auth-proof-row"><span className="proof-icon"><Icon name="lock" size={17}/></span><span>Your library stays private to your account.</span></div>
      </div>
      <div className="auth-story-foot">A little more clarity, one study session at a time.</div>
      <div className="story-orbit orbit-one" /><div className="story-orbit orbit-two" />
    </section>
    <section className="auth-panel-wrap">
      <div className="auth-panel">
        <div className="mobile-brand"><Brand /></div>
        <div className="auth-heading">
          <div className="eyebrow">YOUR PERSONAL STUDY SPACE</div>
          <h2>{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2>
          <p>{mode === 'login' ? 'Pick up where your curiosity left off.' : 'Start building a study space that works for you.'}</p>
        </div>
        {error && <div className="alert alert-error" role="alert">{error}</div>}
        <form className="auth-form" onSubmit={submit}>
          <label className="field-label" htmlFor="email">Email address</label>
          <input id="email" type="email" autoComplete="email" required maxLength={254} placeholder="you@example.com" value={email} onChange={(event) => setEmail(event.target.value)} />
          <div className="password-label"><label className="field-label" htmlFor="password">Password</label>{mode === 'register' && <span>10 characters minimum</span>}</div>
          <input id="password" type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required minLength={10} maxLength={128} placeholder="At least 10 characters" value={password} onChange={(event) => setPassword(event.target.value)} />
          <button className="button button-primary auth-submit" type="submit" disabled={busy}>
            {busy ? <><span className="spinner"/> {mode === 'login' ? 'Signing in…' : 'Creating account…'}</> : <>{mode === 'login' ? 'Sign in' : 'Create account'} <Icon name="arrow" size={18}/></>}
          </button>
        </form>
        <p className="auth-switch">{mode === 'login' ? 'New to StudyPilot?' : 'Already have an account?'} <button type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button></p>
        <div className="auth-security"><Icon name="lock" size={15}/> Your documents are kept in your private workspace</div>
      </div>
    </section>
  </main>
}

function PageHeading({ eyebrow, title, description, action }) {
  return <div className="page-heading">
    <div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{description && <p>{description}</p>}</div>
    {action && <div className="heading-action">{action}</div>}
  </div>
}

function EmptyState({ icon, title, description, action }) {
  return <div className="empty-state"><div className="empty-icon"><Icon name={icon} size={25}/></div><h3>{title}</h3><p>{description}</p>{action}</div>
}

function Dashboard({ user, documents, navigate }) {
  const firstName = user.email.split('@')[0].split(/[._-]/)[0]
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
  const recentDocuments = documents.slice(0, 3)
  return <>
    <PageHeading eyebrow="YOUR LEARNING SPACE" title={`${greeting}, ${firstName}.`} description="A clear place to make progress with what you’re studying." />
    <section className="welcome-card">
      <div className="welcome-copy"><div className="welcome-kicker"><span className="welcome-dot"/> YOUR STUDY DESK</div><h2>Make sense of<br/>what you’re learning.</h2><p>Ask questions about your notes, or turn them into a quick practice session.</p><div className="welcome-actions"><button className="button button-lime" onClick={() => navigate('assistant')}>Ask your materials <Icon name="arrow" size={17}/></button><button className="button button-glass" onClick={() => navigate('library')}>Open my library</button></div></div>
      <div className="welcome-art" aria-hidden="true"><div className="art-glow"/><div className="art-orbit art-orbit-a"/><div className="art-orbit art-orbit-b"/><div className="art-card art-card-back"><div className="art-card-line short"/><div className="art-card-line"/><div className="art-card-line mid"/><div className="art-card-badge"><Icon name="checkCircle" size={17}/></div></div><div className="art-card art-card-front"><div className="art-card-top"><span className="art-mini-logo"><Icon name="spark" size={14}/></span><span>STUDY NOTE</span></div><div className="art-card-title">The big idea</div><div className="art-highlight">Knowledge grows when<br/>we connect the pieces.</div><div className="art-card-line short"/><div className="art-card-line mid"/><div className="art-source"><span/> grounded in your notes</div></div><div className="art-spark spark-a">✳</div><div className="art-spark spark-b">✦</div></div>
    </section>
    <div className="section-row dashboard-section-head"><div><div className="section-title">Your workspace</div><div className="section-subtitle">Everything you need for today’s study session.</div></div></div>
    <div className="feature-grid">
      <button className="feature-card" onClick={() => navigate('library')}><div className="feature-icon icon-purple"><Icon name="book" size={21}/></div><div className="feature-card-title">My library<span className="feature-arrow"><Icon name="arrow" size={17}/></span></div><p>{documents.length === 0 ? 'Add your first study document.' : `${documents.length} ${documents.length === 1 ? 'document' : 'documents'} ready to explore.`}</p><div className="feature-link">{documents.length ? 'Browse your materials' : 'Upload a PDF'} <Icon name="arrow" size={14}/></div></button>
      <button className="feature-card" onClick={() => navigate('assistant')}><div className="feature-icon icon-peach"><Icon name="spark" size={21}/></div><div className="feature-card-title">AI study assistant<span className="feature-arrow"><Icon name="arrow" size={17}/></span></div><p>Ask a question and get an answer grounded in your materials.</p><div className="feature-link">Start a conversation <Icon name="arrow" size={14}/></div></button>
      <button className="feature-card" onClick={() => navigate('quiz')}><div className="feature-icon icon-green"><Icon name="check" size={21}/></div><div className="feature-card-title">Practice quiz<span className="feature-arrow"><Icon name="arrow" size={17}/></span></div><p>Test your understanding with a fresh, focused quiz.</p><div className="feature-link">Build a practice quiz <Icon name="arrow" size={14}/></div></button>
    </div>
    <div className="dashboard-bottom-grid">
      <section className="surface-card recent-card"><div className="section-row"><div><div className="section-title">In your library</div><div className="section-subtitle">Materials ready for a study session</div></div>{documents.length > 0 && <button className="text-button" onClick={() => navigate('library')}>View library <Icon name="arrow" size={15}/></button>}</div>
        {recentDocuments.length === 0 ? <div className="recent-empty"><div className="tiny-file"><Icon name="file" size={19}/></div><div><strong>No materials yet</strong><span>Upload a PDF to make your notes searchable.</span></div><button className="icon-button" aria-label="Open library" onClick={() => navigate('library')}><Icon name="arrow" size={17}/></button></div> : <div className="recent-list">{recentDocuments.map((doc) => <div className="recent-item" key={doc.filename}><div className="document-type"><Icon name="file" size={18}/></div><div className="recent-item-copy"><strong>{doc.filename}</strong><span>{doc.pages_with_text} pages with text · {doc.chunk_count} passages</span></div><button className="icon-button" aria-label={`Open ${doc.filename} in library`} onClick={() => navigate('library')}><Icon name="arrow" size={17}/></button></div>)}</div>}
      </section>
      <section className="tip-card"><div className="tip-icon"><Icon name="sun" size={20}/></div><div className="tip-label">A STUDY TIP</div><h3>Ask specific questions.</h3><p>Questions like “How are these two ideas different?” help you connect concepts across your notes.</p><button onClick={() => navigate('assistant')}>Try it with your assistant <Icon name="arrow" size={15}/></button></section>
    </div>
  </>
}

function Library({ documents, loading, refreshDocuments }) {
  const inputRef = useRef(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [dragging, setDragging] = useState(false)

  async function upload(file) {
    if (!file) return
    setMessage(null)
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setMessage({ type: 'error', text: 'Choose a PDF file to add it to your library.' })
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setMessage({ type: 'error', text: 'This PDF is larger than the 10 MB upload limit.' })
      return
    }
    setBusy(true)
    try {
      const result = await api.upload(file)
      await refreshDocuments()
      setMessage({ type: 'success', text: `${result.filename} is ready. We indexed ${result.chunks_stored} passages across ${result.pages_extracted} pages.` })
    } catch (error) {
      setMessage({ type: 'error', text: error.message })
    } finally {
      setBusy(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  async function removeDocument(filename) {
    if (!window.confirm(`Remove “${filename}” from your library? Its indexed passages will be deleted.`)) return
    setMessage(null)
    try {
      await api.deleteDocument(filename)
      await refreshDocuments()
      setMessage({ type: 'success', text: `${filename} was removed from your library.` })
    } catch (error) {
      setMessage({ type: 'error', text: error.message })
    }
  }

  return <>
    <PageHeading eyebrow="YOUR MATERIALS" title="My library" description="Keep the notes and readings you want to study in one place." />
    <section className={`upload-zone ${dragging ? 'upload-zone-active' : ''} ${busy ? 'upload-zone-busy' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); upload(event.dataTransfer.files?.[0]) }}>
      <input ref={inputRef} type="file" accept="application/pdf,.pdf" className="visually-hidden" onChange={(event) => upload(event.target.files?.[0])} />
      <div className="upload-icon"><Icon name="upload" size={23}/></div>
      <div className="upload-text"><h2>{busy ? 'Adding your document…' : 'Bring your study materials in'}</h2><p>Drop in a PDF and StudyPilot will make it ready to search and practice.</p><div className="upload-note">PDF files · Up to 10 MB · Your documents stay in your private library</div></div>
      <button className="button button-primary upload-button" disabled={busy} onClick={() => inputRef.current?.click()}>{busy ? <><span className="spinner"/> Processing</> : <><Icon name="upload" size={17}/> Choose a PDF</>}</button>
    </section>
    {message && <div className={`alert ${message.type === 'error' ? 'alert-error' : 'alert-success'}`} role="status">{message.text}<button className="alert-dismiss" aria-label="Dismiss" onClick={() => setMessage(null)}><Icon name="close" size={16}/></button></div>}
    <div className="library-list-wrap">
      <div className="section-row library-list-heading"><div><div className="section-title">Your documents <span className="count-pill">{documents.length}</span></div><div className="section-subtitle">Only you can see these materials.</div></div></div>
      {loading ? <div className="loading-row"><span className="spinner spinner-dark"/> Loading your library…</div> : documents.length === 0 ? <div className="surface-card"><EmptyState icon="file" title="Your library is ready for its first PDF" description="Add a reading or set of notes. You’ll be able to ask questions and create quizzes from it." action={<button className="button button-soft" onClick={() => inputRef.current?.click()}>Choose a PDF <Icon name="arrow" size={16}/></button>} /></div> : <div className="document-list">{documents.map((doc) => <article className="document-row" key={doc.filename}><div className="document-type document-type-large"><Icon name="file" size={21}/></div><div className="document-info"><h3 title={doc.filename}>{doc.filename}</h3><p>{doc.pages_with_text} pages with text <span className="dot-separator">·</span> {doc.chunk_count} searchable passages</p></div><div className="document-ready"><span className="status-dot"/> Ready to study</div><button className="icon-button remove-button" aria-label={`Remove ${doc.filename}`} title="Remove document" onClick={() => removeDocument(doc.filename)}><Icon name="trash" size={17}/></button></article>)}</div>}
    </div>
  </>
}

function Assistant({ documents }) {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef(null)
  const bottomRef = useRef(null)
  const starterQuestions = useMemo(() => {
    if (!documents.length) return ['What can I do with StudyPilot?', 'How do I add my study materials?']
    return [`Summarize ${documents[0].filename}`, 'What are the key concepts I should understand?', 'Help me connect two important ideas']
  }, [documents])

  useEffect(() => {
    const bottom = bottomRef.current
    if (typeof bottom?.scrollIntoView === 'function') {
      bottom.scrollIntoView({ behavior: 'smooth', block: 'end' })
    }
  }, [messages, busy])

  async function send(value = question) {
    const text = value.trim()
    if (!text || busy) return
    setQuestion('')
    setError('')
    setMessages((current) => [...current, { role: 'user', content: text }])
    setBusy(true)
    try {
      const result = await api.ask(text)
      setMessages((current) => [...current, { role: 'assistant', content: result.answer }])
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
      inputRef.current?.focus()
    }
  }

  return <>
    <PageHeading eyebrow="LEARN WITH YOUR MATERIALS" title="AI study assistant" description="Ask a question and get an answer grounded in the PDFs in your library." />
    <section className="assistant-shell">
      <div className="assistant-topbar"><div className="assistant-title-wrap"><div className="assistant-avatar"><Icon name="spark" size={19}/></div><div><strong>Your study partner</strong><span><i/> Ready when you are</span></div></div><div className="assistant-source-count"><Icon name="book" size={15}/>{documents.length} {documents.length === 1 ? 'document' : 'documents'}</div></div>
      <div className="chat-scroll">
        {messages.length === 0 ? <div className="chat-welcome"><div className="chat-welcome-mark"><Icon name="spark" size={24}/></div><div className="eyebrow">A QUESTION CAN BE A GOOD START</div><h2>What are you working through?</h2><p>I’ll look through your uploaded materials and explain what they say, with source citations in the answer.</p>{documents.length > 0 ? <div className="starter-list">{starterQuestions.map((starter) => <button key={starter} onClick={() => send(starter)}>{starter}<Icon name="arrow" size={15}/></button>)}</div> : <div className="chat-no-docs"><Icon name="book" size={17}/> Your library is empty. Add a PDF to ask document-grounded questions.</div>}</div> : <div className="message-list">{messages.map((message, index) => <div className={`message-row ${message.role === 'user' ? 'message-user' : ''}`} key={`${index}-${message.role}`}><div className={`message-avatar ${message.role === 'user' ? 'message-avatar-user' : ''}`}>{message.role === 'user' ? <span>{'YOU'}</span> : <Icon name="spark" size={15}/>}</div><div className="message-body"><div className="message-name">{message.role === 'user' ? 'You' : 'StudyPilot'}</div><div className="message-content">{message.content}</div></div></div>)}{busy && <div className="message-row"><div className="message-avatar"><Icon name="spark" size={15}/></div><div className="message-body"><div className="message-name">StudyPilot</div><div className="thinking"><span/><span/><span/><em>Looking through your materials</em></div></div></div>}{error && <div className="inline-chat-error" role="alert">{error}</div>}<div ref={bottomRef}/></div>}
      </div>
      <form className="chat-composer" onSubmit={(event) => { event.preventDefault(); send() }}><textarea ref={inputRef} rows="1" maxLength="4000" placeholder={documents.length ? 'Ask something about your study materials…' : 'Add a PDF to start asking questions…'} value={question} disabled={!documents.length || busy} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); send() } }} /><button className="send-button" type="submit" disabled={!question.trim() || busy || !documents.length} aria-label="Send question"><Icon name="arrow" size={19}/></button><div className="composer-foot"><span><Icon name="lock" size={13}/> Answers use your private library</span><span>Enter to send <b>·</b> Shift + Enter for a new line</span></div></form>
    </section>
    <div className="assistant-disclaimer"><Icon name="spark" size={15}/> AI responses may be imperfect. Check the cited pages in your materials.</div>
  </>
}

function Quiz({ documents }) {
  const [topic, setTopic] = useState('')
  const [count, setCount] = useState(5)
  const [quiz, setQuiz] = useState(null)
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function create(event) {
    event.preventDefault()
    if (!topic.trim()) return
    setBusy(true)
    setError('')
    try {
      const generated = await api.createQuiz(topic.trim(), count)
      setQuiz(generated)
      setAnswers({})
      setResult(null)
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
    }
  }

  async function submit(event) {
    event.preventDefault()
    if (!quiz || Object.keys(answers).length !== quiz.questions.length) return
    setBusy(true)
    setError('')
    try {
      setResult(await api.submitQuiz(quiz.quiz_id, answers))
    } catch (reason) {
      setError(reason.message)
    } finally {
      setBusy(false)
    }
  }

  function reset() { setQuiz(null); setResult(null); setAnswers({}); setError('') }

  return <>
    <PageHeading eyebrow="PRACTICE & RECALL" title="Practice quiz" description="Turn a topic from your materials into a short check of what you understand." />
    {!quiz ? <div className="quiz-layout"><section className="surface-card quiz-builder"><div className="quiz-builder-icon"><Icon name="check" size={21}/></div><div className="eyebrow">A QUIZ FROM YOUR LIBRARY</div><h2>What would you like to practice?</h2><p>Questions are created from the material you’ve uploaded, with explanations to help you review.</p>{error && <div className="alert alert-error" role="alert">{error}</div>}
      {documents.length === 0 && <div className="alert alert-warn"><Icon name="file" size={17}/> Add a PDF to your library before generating a quiz.</div>}
      <form className="quiz-form" onSubmit={create}><label className="field-label" htmlFor="quiz-topic">Topic or concept</label><input id="quiz-topic" required maxLength={300} placeholder="For example, decision trees" value={topic} onChange={(event) => setTopic(event.target.value)} disabled={!documents.length || busy}/><div className="quiz-count-label"><span className="field-label">Number of questions</span><span>Choose a comfortable session length</span></div><div className="count-options">{[3, 5, 7, 10].map((number) => <button key={number} type="button" className={count === number ? 'count-option selected' : 'count-option'} onClick={() => setCount(number)} disabled={!documents.length || busy}><strong>{number}</strong><span>{number === 3 ? 'Quick' : number === 5 ? 'Focused' : number === 7 ? 'Deep dive' : 'Full review'}</span></button>)}</div><button className="button button-primary quiz-create" type="submit" disabled={!documents.length || busy || !topic.trim()}>{busy ? <><span className="spinner"/> Building your quiz…</> : <>Create my quiz <Icon name="arrow" size={17}/></>}</button></form>
    </section><aside className="quiz-side-card"><div className="quiz-side-art"><div className="quiz-sheet"><div className="quiz-sheet-dot"/><div className="quiz-sheet-line line-wide"/><div className="quiz-sheet-line"/><div className="quiz-sheet-choice checked"><span>✓</span><i/></div><div className="quiz-sheet-choice"><span/><i/></div><div className="quiz-sheet-choice"><span/><i/></div></div><div className="quiz-float float-check"><Icon name="checkCircle" size={18}/></div><div className="quiz-float float-star">✳</div></div><div className="eyebrow">SMALL STEPS ADD UP</div><h3>Practice helps ideas stick.</h3><p>Each answer comes with an explanation so you can see why it’s right and revisit the source.</p><div className="quiz-side-foot"><Icon name="lock" size={15}/> Answer keys stay private until you submit.</div></aside></div> : <section className="quiz-active">
      <div className="quiz-active-head"><div><div className="eyebrow">{result ? 'YOUR REVIEW' : 'TAKE YOUR TIME'}</div><h2>{quiz.topic}</h2><p>{quiz.questions.length} questions <span>·</span> Created from your study materials</p></div>{!result && <button className="quiet-button" onClick={reset}>Start over</button>}</div>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {result ? <div className="quiz-results"><div className="score-card"><div className="score-ring" style={{ '--score': `${result.percentage}%` }}><div><strong>{result.percentage}<small>%</small></strong><span>YOUR SCORE</span></div></div><div className="score-copy"><span className="score-kicker">SESSION COMPLETE</span><h3>{result.score === result.total_questions ? 'Excellent work.' : result.percentage >= 70 ? 'You’re building momentum.' : 'A good chance to review.'}</h3><p>You got <strong>{result.score} out of {result.total_questions}</strong> questions right. Your explanations are below.</p></div></div><div className="review-heading"><div className="section-title">Answer review</div><div className="section-subtitle">Review each answer and the reasoning behind it.</div></div><div className="review-list">{result.results.map((item, index) => <article className="review-item" key={index}><div className={`review-status ${item.is_correct ? 'review-correct' : 'review-incorrect'}`}>{item.is_correct ? <Icon name="checkCircle" size={18}/> : <span>{index + 1}</span>}</div><div className="review-content"><h3>{item.question}</h3><div className="review-answer-lines"><span className={item.is_correct ? 'answer-good' : 'answer-bad'}>Your answer: {item.selected_answer}</span>{!item.is_correct && <span className="answer-good">Correct answer: {item.correct_answer}</span>}</div><p>{item.explanation}</p></div></article>)}</div><button className="button button-primary new-quiz-button" onClick={reset}>Create another quiz <Icon name="arrow" size={17}/></button></div> : <form onSubmit={submit} className="quiz-question-list">{quiz.questions.map((item, index) => <article className="question-card" key={item.question_id}><div className="question-meta"><span>QUESTION {String(index + 1).padStart(2, '0')}</span><span>{index + 1} OF {quiz.questions.length}</span></div><h3>{item.question}</h3><div className="answer-options">{Object.entries(item.options).map(([letter, text]) => <label key={letter} className={`answer-option ${answers[String(item.question_id)] === letter ? 'answer-selected' : ''}`}><input type="radio" name={`question-${item.question_id}`} value={letter} checked={answers[String(item.question_id)] === letter} onChange={() => setAnswers((current) => ({ ...current, [String(item.question_id)]: letter }))}/><span className="option-letter">{letter}</span><span className="option-copy">{text}</span>{answers[String(item.question_id)] === letter && <Icon name="checkCircle" size={17}/>}</label>)}</div></article>)}<div className="quiz-submit-row"><span>{Object.keys(answers).length} of {quiz.questions.length} answered</span><button className="button button-primary" type="submit" disabled={busy || Object.keys(answers).length !== quiz.questions.length}>{busy ? <><span className="spinner"/> Checking your answers…</> : <>Submit my answers <Icon name="arrow" size={17}/></>}</button></div></form>}
    </section>}
  </>
}

class AppErrorBoundary extends Component {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch(error, info) {
    console.error('StudyPilot interface error', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return <main className="boot-screen"><section className="surface-card" role="alert" style={{ maxWidth: 480, padding: 28, textAlign: 'center' }}><Brand/><h1 style={{ margin: '28px 0 8px', color: '#343349', fontSize: 22 }}>This page could not be displayed</h1><p style={{ color: '#77768b', lineHeight: 1.6 }}>Your account and documents are still safe. Reload StudyPilot to try again.</p><button className="button button-primary" onClick={() => window.location.reload()}>Reload StudyPilot</button></section></main>
    }
    return this.props.children
  }
}

function StudyPilotApp() {
  const [user, setUser] = useState(null)
  const [page, setPage] = useState('home')
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [authChecked, setAuthChecked] = useState(false)
  const [globalError, setGlobalError] = useState('')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [signingOut, setSigningOut] = useState(false)

  const refreshDocuments = useCallback(async () => {
    const response = await api.documents()
    setDocuments(response.items)
  }, [])

  useEffect(() => {
    let mounted = true
    api.me().then((response) => {
      if (!mounted) return
      setUser(response.user)
      return api.documents().then((documentsResponse) => { if (mounted) setDocuments(documentsResponse.items) })
    }).catch((error) => {
      if (mounted && error.status !== 401) setGlobalError(error.message)
    }).finally(() => { if (mounted) { setLoading(false); setAuthChecked(true) } })
    return () => { mounted = false }
  }, [])

  async function signOut() {
    setSigningOut(true)
    try {
      await api.logout()
    } catch (error) {
      setGlobalError(error.message)
      setSigningOut(false)
      return
    }
    setUser(null)
    setDocuments([])
    setPage('home')
    setSigningOut(false)
  }

  function authenticated(userData) {
    setUser(userData)
    setGlobalError('')
    setLoading(true)
    api.documents().then((response) => setDocuments(response.items)).catch((error) => setGlobalError(error.message)).finally(() => setLoading(false))
  }

  function navigate(nextPage) {
    setPage(nextPage)
    setMobileMenu(false)
    setGlobalError('')
  }

  if (!authChecked || loading && !user) return <div className="boot-screen"><Brand/><div className="boot-loader"><span className="spinner spinner-dark"/> Preparing your study space…</div></div>
  if (!user) return <AuthScreen onAuthenticated={authenticated} />

  const activeNav = navItems.find((item) => item.id === page) || navItems[0]
  return <div className="app-shell min-h-screen">
    <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand-row"><Brand/><button className="mobile-close icon-button" aria-label="Close menu" onClick={() => setMobileMenu(false)}><Icon name="close"/></button></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav className="side-nav" aria-label="Main navigation">{navItems.map((item) => <button className={`nav-item ${page === item.id ? 'nav-active' : ''}`} key={item.id} onClick={() => navigate(item.id)}><Icon name={item.icon} size={19}/><span>{item.label}</span>{item.id === 'library' && documents.length > 0 && <span className="nav-count">{documents.length}</span>}</button>)}</nav>
      <div className="sidebar-spacer"/>
      <div className="sidebar-note"><div className="sidebar-note-icon"><Icon name="lock" size={16}/></div><strong>Your space, your pace.</strong><span>Your library is private to your account.</span></div>
      <div className="sidebar-user"><div className="user-avatar">{user.email.slice(0, 1).toUpperCase()}</div><div className="user-copy"><strong>{user.email.split('@')[0]}</strong><span>{user.email}</span></div><button className="icon-button signout-button" aria-label="Sign out" title="Sign out" onClick={signOut} disabled={signingOut}><Icon name="logout" size={17}/></button></div>
    </aside>
    {mobileMenu && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileMenu(false)}/>}
    <main className="main-area">
      <header className="topbar"><button className="mobile-menu-button icon-button" aria-label="Open navigation" onClick={() => setMobileMenu(true)}><Icon name="menu"/></button><div className="breadcrumb"><span>StudyPilot</span><b>/</b><strong>{activeNav.label}</strong></div><div className="topbar-right"><div className="privacy-indicator"><span className="privacy-indicator-dot"/><span>Private workspace</span></div><div className="topbar-avatar">{user.email.slice(0, 1).toUpperCase()}</div></div></header>
      <div className="content-wrap">
        {globalError && <div className="alert alert-error global-alert" role="alert">{globalError}<button className="alert-dismiss" aria-label="Dismiss" onClick={() => setGlobalError('')}><Icon name="close" size={16}/></button></div>}
        <div className={page === 'home' ? '' : 'page-hidden'}><Dashboard user={user} documents={documents} navigate={navigate}/></div>
        <div className={page === 'library' ? '' : 'page-hidden'}><Library documents={documents} loading={loading} refreshDocuments={refreshDocuments}/></div>
        <div className={page === 'assistant' ? '' : 'page-hidden'}><Assistant documents={documents}/></div>
        <div className={page === 'quiz' ? '' : 'page-hidden'}><Quiz documents={documents}/></div>
        <footer className="app-footer"><Brand compact/><span>Thoughtful tools for curious minds.</span><span className="footer-version">STUDYPILOT · LEARN AT YOUR PACE</span></footer>
      </div>
    </main>
  </div>
}

export default function App() {
  return <AppErrorBoundary><StudyPilotApp /></AppErrorBoundary>
}
