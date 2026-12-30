import { useState, useEffect, useRef } from "react";
import {
  ArrowUp,
  ArrowUpRight,
  BookOpen,
  FileText,
  Menu,
  MessageSquare,
  PanelLeft,
  PenLine,
  Search,
  Sparkles,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { Reader } from "./Reader";
import "./desk.css";

type Paper = { id: string; title: string; chunks: number };
type Citation = { page_number: number; quote: string; chunk_index: number };
type Reply = { answer: string; citations: Citation[] };
type Turn = { question: string; reply: Reply };
const questions = [
  "What is the main contribution?",
  "Which methods did the authors use?",
  "What were the key results?",
];
const isl = "d86d2421-75d2-45a7-a2b4-1ba6155ded4b";

async function api<T>(url: string, options?: RequestInit): Promise<T> {
  const r = await fetch("/api" + url, options);
  const data = await r.json().catch(() => null);
  if (!r.ok || !data)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Check FastAPI on port 8000 (" + r.status + ").",
    );
  return data;
}
function json(data: unknown, method = "POST") {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
}
function message(e: unknown) {
  return e instanceof Error ? e.message : "Request failed";
}
function historyFor(id: string): Turn[] {
  try {
    return JSON.parse(sessionStorage.getItem("paperlens:" + id) || "[]");
  } catch {
    return [];
  }
}

// The backend appends [Page N] to each claim in citation order.
// Only restructure the answer if every marker matches the source metadata.
function AnswerView({
  reply,
  onPage,
}: {
  reply: Reply;
  onPage: (page: number) => void;
}) {
  const sources = new Map<number, Set<string>>();
  for (const c of reply.citations) {
    const group = sources.get(c.page_number) ?? new Set<string>();
    group.add(c.quote.trim().replace(/\s+/g, " "));
    sources.set(c.page_number, group);
  }
  const parts = reply.answer.trim().split(/\[Page (\d+)\]/g);
  const aligned =
    sources.size > 0 &&
    parts.length === 2 * reply.citations.length + 1 &&
    parts[parts.length - 1].trim() === "" &&
    reply.citations.every(
      (c, i) =>
        Number(parts[i * 2 + 1]) === c.page_number && parts[i * 2].trim(),
    );
  const claims = aligned
    ? reply.citations
        .map((c, i) => ({ page: c.page_number, text: parts[i * 2].trim() }))
        .filter(
          (v, i, a) =>
            a.findIndex((w) => w.page === v.page && w.text === v.text) === i,
        )
    : [];
  // Recognize only simple metric statements. Preserve qualified claims as prose.
  const metrics = claims.map((c) =>
    c.text.match(
      /^(?:The )?(top[- ]\d+ accuracy|macro[- ]F1(?: score)?|precision|recall|accuracy|F1 score)(?: achieved by the (?:proposed )?(?:four-stream )?model)? (?:is|was|of|:)\s*(\d+(?:\.\d+)?%(?:\s*\(±\s*[\d.]+\))?)\.?$/i,
    ),
  );
  const table =
    metrics.length > 1 &&
    metrics.every(Boolean) &&
    new Set(metrics.map((m) => m?.[1].toLowerCase())).size === metrics.length;
  function mark(n: number) {
    return sources.size > 1 ? (
      <sup style={{ color: "#125b50", marginLeft: 5 }}>
        [{Array.from(sources.keys()).indexOf(n) + 1}]
      </sup>
    ) : null;
  }
  return (
    <>
      {!aligned ? (
        <p className="reply">{reply.answer}</p>
      ) : table ? (
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontVariantNumeric: "tabular-nums",
            marginBottom: 12,
          }}
          aria-label="Reported metrics"
        >
          <thead>
            <tr
              style={{ background: "#edf4ef", fontSize: 12, color: "#47625b" }}
            >
              <th style={{ padding: 9, textAlign: "left" }}>Metric</th>
              <th style={{ padding: 9, textAlign: "right" }}>Result</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m, i) => (
              <tr key={i} style={{ borderBottom: "1px solid #dfe5df" }}>
                <td style={{ padding: 10 }}>
                  {m![1][0].toUpperCase() + m![1].slice(1)}
                </td>
                <td
                  style={{ padding: 10, textAlign: "right", fontWeight: 650 }}
                >
                  {m![2]}
                  {mark(claims[i].page)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : claims.length === 1 ? (
        <p className="reply">{claims[0].text}</p>
      ) : (
        <ul style={{ listStyle: "disc", paddingLeft: 18 }}>
          {claims.map((c, i) => (
            <li key={i} className="reply" style={{ marginBottom: 6 }}>
              {c.text}
              {mark(c.page)}
            </li>
          ))}
        </ul>
      )}
      {Array.from(sources, ([page, quotes]) => (
        <div
          key={page}
          style={{
            display: "flex",
            alignItems: "center",
            flexWrap: "wrap",
            background: "#f4f7f4",
            borderRadius: 10,
            marginTop: 10,
          }}
        >
          <button
            className="quote"
            style={{ width: "auto", margin: 0, background: "transparent" }}
            onClick={() => onPage(page)}
          >
            <b style={{ margin: 0 }}>
              {mark(page)} Page {page} ↗
            </b>
          </button>
          <details
            style={{
              flex: "1 1 135px",
              padding: "8px 12px",
              fontSize: 13,
              minWidth: 0,
            }}
          >
            <summary style={{ cursor: "pointer", color: "#47625b" }}>
              {quotes.size} supporting {quotes.size === 1 ? "quote" : "quotes"}
            </summary>
            {Array.from(quotes, (q) => (
              <p key={q} style={{ marginTop: 8, lineHeight: 1.55 }}>
                “{q}”
              </p>
            ))}
          </details>
        </div>
      ))}
    </>
  );
}

function Chat({
  paper,
  onPage,
  onIndex,
  busy,
}: {
  paper: Paper;
  onPage: (n: number) => void;
  onIndex: () => void;
  busy: boolean;
}) {
  const [turns, setTurns] = useState<Turn[]>(() => historyFor(paper.id));
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const thread = useRef<HTMLDivElement>(null);
  const req = useRef<AbortController | null>(null);
  useEffect(() => () => req.current?.abort(), []);
  useEffect(() => {
    try {
      sessionStorage.setItem("paperlens:" + paper.id, JSON.stringify(turns));
    } catch {
      /* In-memory history still works. */
    }
    if (thread.current) thread.current.scrollTop = thread.current.scrollHeight;
  }, [turns, loading, paper.id]);
  async function ask(q: string) {
    const question = q.trim();
    if (!question || loading || !paper.chunks) return;
    req.current = new AbortController();
    setError("");
    setQuery(question);
    setLoading(true);
    try {
      const reply = await api<Reply>("/papers/" + paper.id + "/ask", {
        ...json({ query: question, top_k: 5 }),
        signal: req.current.signal,
      });
      setTurns((old) => [...old, { question, reply }]);
      setQuery("");
    } catch (e) {
      setError(message(e));
    } finally {
      setLoading(false);
    }
  }
  return (
    <section className="chat">
      <div className="tools">
        <strong>
          <MessageSquare />
          Ask this paper
        </strong>
        <button
          aria-label="Clear conversation"
          title="Clear conversation"
          disabled={loading || !turns.length}
          onClick={() => {
            if (confirm("Clear this conversation?")) setTurns([]);
          }}
        >
          <Trash2 />
        </button>
      </div>
      <div className="thread" ref={thread} aria-live="polite">
        {!paper.chunks ? (
          <div className="welcome">
            <BookOpen className="spark" />
            <h2>Prepare this paper</h2>
            <p>Index the text to search it and ask questions.</p>
            <button className="primary" disabled={busy} onClick={onIndex}>
              Index paper
            </button>
          </div>
        ) : (
          !turns.length &&
          !loading && (
            <div className="welcome">
              <Sparkles className="spark" />
              <h2>Where shall we start?</h2>
              <p>
                Ask a question about this paper. Select a citation to read the
                original page.
              </p>
              {questions.map((q) => (
                <button className="suggest" key={q} onClick={() => ask(q)}>
                  {q}
                  <ArrowUpRight />
                </button>
              ))}
            </div>
          )
        )}
        {turns.map(({ question, reply }, i) => (
          <div key={i}>
            <div className="question">{question}</div>
            <div className="by">
              <Sparkles />
              PaperLens
            </div>
            <AnswerView reply={reply} onPage={onPage} />
          </div>
        ))}
        {loading && (
          <>
            <div className="question">{query}</div>
            <div className="by">
              <Sparkles />
              Reading passages…
            </div>
          </>
        )}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          ask(query);
        }}
      >
        <textarea
          rows={2}
          aria-label="Question"
          maxLength={1000}
          placeholder="Ask a question about this paper…"
          value={query}
          disabled={loading || !paper.chunks}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              ask(query);
            }
          }}
        />
        <div className="row">
          <small>Ollama · Local model</small>
          <button
            className="primary"
            aria-label="Send question"
            disabled={loading || !query.trim() || !paper.chunks}
          >
            <ArrowUp />
          </button>
        </div>
      </form>
      <div className="note">Check answers against the cited pages.</div>
    </section>
  );
}

export default function App() {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [id, setId] = useState(isl);
  const [page, setPage] = useState(1);
  const [menu, setMenu] = useState(false);
  const [reading, setReading] = useState(false);
  const [drag, setDrag] = useState(false);
  const [filter, setFilter] = useState("");
  const [busy, setBusy] = useState("Loading library…");
  const [error, setError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const paper = papers.find((p) => p.id === id);
  function select(key: string) {
    setId(key);
    setPage(1);
    setMenu(false);
    setReading(false);
    setError("");
  }
  async function load() {
    setError("");
    setBusy("Loading library…");
    try {
      const list = await api<Paper[]>("/library");
      setPapers(list);
      select(list.find((p) => p.id === id)?.id ?? list[0]?.id ?? "");
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  }
  useEffect(() => {
    document.title = "PaperLens";
    void load();
  }, []);
  async function rename(p: Paper, title: string) {
    const result = await api<{ title: string }>(
      "/library/" + p.id,
      json({ title }, "PUT"),
    );
    setPapers((old) =>
      old.map((x) => (x.id === p.id ? { ...x, title: result.title } : x)),
    );
  }
  async function index(key: string) {
    setBusy("Indexing paper…");
    setError("");
    try {
      const result = await api<{ total_chunks: number }>(
        "/papers/" + key + "/index",
        { method: "POST" },
      );
      setPapers((old) =>
        old.map((p) =>
          p.id === key ? { ...p, chunks: result.total_chunks } : p,
        ),
      );
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  }
  async function upload(file?: File) {
    if (!file || busy) return;
    setMenu(false);
    setError("");
    if (!/\.pdf$/i.test(file.name) || file.size > 10485760) {
      setError("Choose a PDF up to 10 MiB.");
      return;
    }
    setBusy("Uploading PDF…");
    try {
      const data = new FormData();
      data.append("file", file);
      const result = await api<{ paper_id: string }>("/upload", {
        method: "POST",
        body: data,
      });
      const p = {
        id: result.paper_id,
        title: file.name.slice(0, -4).trim() || "Untitled",
        chunks: 0,
      };
      setFilter("");
      setPapers((old) => [p, ...old]);
      select(p.id);
      await rename(p, p.title);
      await index(p.id);
    } catch (e) {
      setError(message(e));
      setBusy("");
    }
  }
  const visible = papers.filter((p) =>
    p.title.toLowerCase().includes(filter.toLowerCase()),
  );
  return (
    <div
      className="desk"
      onDragOver={(e) => {
        e.preventDefault();
        if (!busy) setDrag(true);
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null))
          setDrag(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        void upload(e.dataTransfer.files[0]);
      }}
    >
      {drag && <div className="drag">Drop a PDF to add it to your library</div>}
      {menu && (
        <button
          className="shade"
          aria-label="Close library"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={"rail " + (menu ? "open" : "")}>
        <div className="brand">
          <span className="logo">
            <BookOpen />
          </span>
          PaperLens
          <button
            aria-label="Close"
            className="mobile"
            onClick={() => setMenu(false)}
          >
            <X />
          </button>
        </div>
        <input
          ref={input}
          type="file"
          hidden
          accept=".pdf,application/pdf"
          onChange={(e) => {
            void upload(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <button
          className="primary"
          disabled={!!busy}
          onClick={() => input.current?.click()}
        >
          <Upload />
          Upload PDF
        </button>
        <label className="search">
          <Search />
          <input
            placeholder="Search library"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
        </label>
        <div className="caption">
          My library <span>{papers.length}</span>
        </div>
        <div className="papers">
          {visible.map((p) => (
            <button
              key={p.id}
              disabled={!!busy}
              className={"paper " + (id === p.id ? "active" : "")}
              onClick={() => select(p.id)}
            >
              <FileText />
              <span>
                <b>{p.title}</b>
                <small>
                  {p.chunks ? p.chunks + " chunks" : "Needs indexing"}
                </small>
              </span>
            </button>
          ))}
          {!visible.length && filter && <small>No matching papers</small>}
        </div>
        <div className="foot">
          <span className="avatar">SP</span>
          <div>
            Samiksha Paliwal
            <br />
            <small>Local workspace</small>
          </div>
        </div>
      </aside>
      <main className="work">
        <header className="bar">
          <button
            aria-label="Open library"
            className="mobile"
            onClick={() => setMenu(true)}
          >
            <Menu />
          </button>
          <h1>{paper?.title ?? "Research workspace"}</h1>
          {paper && (
            <button
              aria-label="Rename paper"
              disabled={!!busy}
              onClick={() => {
                const name = prompt("Paper title", paper.title)?.trim();
                if (name)
                  rename(paper, name).catch((e) => setError(message(e)));
              }}
            >
              <PenLine />
            </button>
          )}
          <span className="pill" role="status">
            {busy || (paper?.chunks ? paper.chunks + " chunks" : "Local PDF")}
          </span>
        </header>
        {error && (
          <div className="error" role="alert">
            {error} <button onClick={load}>Refresh library</button>
          </div>
        )}
        {paper ? (
          <>
            <div className="switch">
              <button
                className={reading ? "on" : ""}
                onClick={() => setReading(true)}
              >
                Paper
              </button>
              <button
                className={!reading ? "on" : ""}
                onClick={() => setReading(false)}
              >
                Chat
              </button>
            </div>
            <div className={"split " + (reading ? "reading" : "asking")}>
              <Reader key={"pdf" + id} id={id} page={page} go={setPage} />
              <Chat
                key={id}
                paper={paper}
                busy={!!busy}
                onIndex={() => index(id)}
                onPage={(n) => {
                  setPage(n);
                  setReading(true);
                }}
              />
            </div>
          </>
        ) : (
          !busy && (
            <div className="empty">
              <PanelLeft className="spark" />
              <h2>Your research library</h2>
              <p>Drop a PDF here or select a file up to 10 MiB.</p>
              <button
                className="primary"
                onClick={() => input.current?.click()}
              >
                Choose PDF
              </button>
            </div>
          )
        )}
      </main>
    </div>
  );
}
