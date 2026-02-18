import { useState, useEffect } from "react";

const API = "http://localhost:8000";

// Markdown-like renderer for the digest
function DigestRenderer({ text }) {
  const lines = text.split("\n");
  return (
    <div className="digest-body">
      {lines.map((line, i) => {
        if (line.startsWith("## ")) return <h2 key={i}>{line.slice(3)}</h2>;
        if (line.startsWith("### ")) return <h3 key={i}>{line.slice(4)}</h3>;
        if (line.startsWith("- ")) return <li key={i}>{line.slice(2)}</li>;
        if (line.trim() === "") return <br key={i} />;
        return <p key={i}>{line}</p>;
      })}
    </div>
  );
}

export default function App() {
  const [config, setConfig] = useState(null);
  const [digest, setDigest] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    fetch(`${API}/api/config`)
      .then((r) => r.json())
      .then(setConfig)
      .catch(() => setConfig(null));
  }, []);

  useEffect(() => {
    let timer;
    if (loading) {
      setElapsed(0);
      timer = setInterval(() => setElapsed((e) => e + 1), 1000);
    }
    return () => clearInterval(timer);
  }, [loading]);

  const runDigest = async () => {
    setLoading(true);
    setError(null);
    setDigest(null);
    try {
      const res = await fetch(`${API}/api/run-digest`, { method: "POST" });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Server error");
      }
      const data = await res.json();
      setDigest(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = () => {
    if (digest) navigator.clipboard.writeText(digest.digest);
  };

  return (
    <div style={styles.root}>
      {/* Header */}
      <header style={styles.header}>
        <div style={styles.headerInner}>
          <div style={styles.logo}>
            <span style={styles.logoIcon}>𝕏</span>
            <span style={styles.logoText}>Digest</span>
          </div>
          <p style={styles.tagline}>Your daily Twitter intelligence briefing</p>
        </div>
      </header>

      <main style={styles.main}>
        {/* Config Card */}
        {config && (
          <div style={styles.configCard}>
            <div style={styles.configGrid}>
              <Pill label="Model" value={`${config.llm_provider} / ${config.llm_model}`} color="#60a5fa" />
              <Pill label="Method" value={config.twitter_method} color="#34d399" />
              <Pill label="Tweets" value={config.tweets_to_fetch} color="#f472b6" />
            </div>
            {config.topics_of_interest.length > 0 && (
              <div style={styles.topics}>
                <span style={styles.topicLabel}>Watching: </span>
                {config.topics_of_interest.map((t) => (
                  <span key={t} style={styles.topic}>{t}</span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* CTA */}
        <div style={styles.ctaSection}>
          <button
            style={{
              ...styles.btn,
              ...(loading ? styles.btnLoading : {}),
            }}
            onClick={runDigest}
            disabled={loading}
          >
            {loading ? (
              <>
                <Spinner />
                <span>Fetching & analysing tweets… {elapsed}s</span>
              </>
            ) : (
              <>
                <span style={styles.btnIcon}>⚡</span>
                <span>Generate Today's Digest</span>
              </>
            )}
          </button>
          {loading && (
            <p style={styles.loadingHint}>
              The agent is fetching up to {config?.tweets_to_fetch || 200} tweets and
              summarising them — this takes ~30–90 seconds.
            </p>
          )}
        </div>

        {/* Error */}
        {error && (
          <div style={styles.errorCard}>
            <span style={styles.errorIcon}>⚠️</span>
            <div>
              <strong>Something went wrong</strong>
              <p style={styles.errorMsg}>{error}</p>
            </div>
          </div>
        )}

        {/* Digest Output */}
        {digest && (
          <div style={styles.digestCard}>
            <div style={styles.digestHeader}>
              <div>
                <span style={styles.digestBadge}>✓ Digest ready</span>
                <span style={styles.digestTime}>
                  Generated at {new Date(digest.generated_at).toLocaleTimeString()}
                </span>
              </div>
              <button style={styles.copyBtn} onClick={copyToClipboard}>
                📋 Copy
              </button>
            </div>
            <div style={styles.digestContent}>
              <DigestRenderer text={digest.digest} />
            </div>
          </div>
        )}
      </main>

      <footer style={styles.footer}>
        Twitter Digest Agent • Powered by LangChain
      </footer>

      <style>{css}</style>
    </div>
  );
}

function Pill({ label, value, color }) {
  return (
    <div style={styles.pill}>
      <span style={{ ...styles.pillDot, background: color }} />
      <span style={styles.pillLabel}>{label}:</span>
      <span style={styles.pillValue}>{value}</span>
    </div>
  );
}

function Spinner() {
  return <span style={styles.spinner} className="spin" />;
}

const styles = {
  root: {
    minHeight: "100vh",
    background: "#0a0a0f",
    color: "#e2e8f0",
    fontFamily: "'Georgia', 'Times New Roman', serif",
    display: "flex",
    flexDirection: "column",
  },
  header: {
    borderBottom: "1px solid #1e293b",
    background: "linear-gradient(180deg, #0f172a 0%, #0a0a0f 100%)",
    padding: "32px 24px 28px",
  },
  headerInner: {
    maxWidth: 760,
    margin: "0 auto",
  },
  logo: {
    display: "flex",
    alignItems: "baseline",
    gap: 10,
    marginBottom: 6,
  },
  logoIcon: {
    fontSize: 32,
    fontWeight: 700,
    color: "#38bdf8",
  },
  logoText: {
    fontSize: 28,
    fontWeight: 700,
    letterSpacing: "-0.02em",
    color: "#f1f5f9",
  },
  tagline: {
    color: "#64748b",
    fontSize: 14,
    margin: 0,
    fontStyle: "italic",
  },
  main: {
    maxWidth: 760,
    margin: "0 auto",
    padding: "32px 24px",
    flex: 1,
    width: "100%",
    boxSizing: "border-box",
  },
  configCard: {
    background: "#0f172a",
    border: "1px solid #1e293b",
    borderRadius: 12,
    padding: "16px 20px",
    marginBottom: 28,
  },
  configGrid: {
    display: "flex",
    gap: 16,
    flexWrap: "wrap",
    marginBottom: 12,
  },
  pill: {
    display: "flex",
    alignItems: "center",
    gap: 6,
    fontSize: 13,
  },
  pillDot: {
    width: 7,
    height: 7,
    borderRadius: "50%",
  },
  pillLabel: {
    color: "#64748b",
  },
  pillValue: {
    color: "#cbd5e1",
    fontFamily: "monospace",
  },
  topics: {
    display: "flex",
    flexWrap: "wrap",
    gap: 6,
    alignItems: "center",
    fontSize: 12,
  },
  topicLabel: {
    color: "#64748b",
  },
  topic: {
    background: "#1e293b",
    color: "#94a3b8",
    borderRadius: 4,
    padding: "2px 8px",
    fontSize: 12,
  },
  ctaSection: {
    textAlign: "center",
    marginBottom: 32,
  },
  btn: {
    display: "inline-flex",
    alignItems: "center",
    gap: 10,
    background: "linear-gradient(135deg, #0ea5e9 0%, #6366f1 100%)",
    color: "#fff",
    border: "none",
    borderRadius: 10,
    padding: "14px 32px",
    fontSize: 16,
    fontWeight: 600,
    cursor: "pointer",
    letterSpacing: "0.01em",
    transition: "opacity 0.2s, transform 0.1s",
    boxShadow: "0 4px 24px rgba(14,165,233,0.25)",
  },
  btnLoading: {
    opacity: 0.75,
    cursor: "not-allowed",
  },
  btnIcon: {
    fontSize: 18,
  },
  loadingHint: {
    color: "#475569",
    fontSize: 13,
    marginTop: 12,
    fontStyle: "italic",
  },
  spinner: {
    display: "inline-block",
    width: 16,
    height: 16,
    border: "2px solid rgba(255,255,255,0.3)",
    borderTop: "2px solid #fff",
    borderRadius: "50%",
  },
  errorCard: {
    display: "flex",
    gap: 12,
    alignItems: "flex-start",
    background: "#1c0a0a",
    border: "1px solid #7f1d1d",
    borderRadius: 10,
    padding: "16px 20px",
    marginBottom: 24,
    fontSize: 14,
  },
  errorIcon: {
    fontSize: 20,
    flexShrink: 0,
  },
  errorMsg: {
    color: "#fca5a5",
    margin: "4px 0 0",
    fontFamily: "monospace",
    fontSize: 13,
  },
  digestCard: {
    background: "#0f172a",
    border: "1px solid #1e293b",
    borderRadius: 14,
    overflow: "hidden",
  },
  digestHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "14px 20px",
    borderBottom: "1px solid #1e293b",
    background: "#0a0f1e",
  },
  digestBadge: {
    background: "#052e16",
    color: "#4ade80",
    borderRadius: 4,
    padding: "2px 8px",
    fontSize: 12,
    fontWeight: 600,
    marginRight: 10,
  },
  digestTime: {
    color: "#475569",
    fontSize: 12,
  },
  copyBtn: {
    background: "#1e293b",
    color: "#94a3b8",
    border: "1px solid #334155",
    borderRadius: 6,
    padding: "6px 12px",
    fontSize: 13,
    cursor: "pointer",
  },
  digestContent: {
    padding: "24px 28px",
    lineHeight: 1.75,
    fontSize: 15,
  },
  footer: {
    textAlign: "center",
    color: "#1e293b",
    fontSize: 12,
    padding: "16px",
    borderTop: "1px solid #0f172a",
  },
};

const css = `
  * { box-sizing: border-box; }
  body { margin: 0; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .spin { animation: spin 0.8s linear infinite; }
  .digest-body h2 {
    font-size: 20px; color: #f1f5f9; margin: 28px 0 10px;
    border-bottom: 1px solid #1e293b; padding-bottom: 6px;
  }
  .digest-body h3 {
    font-size: 16px; color: #94a3b8; margin: 20px 0 8px;
    text-transform: uppercase; letter-spacing: 0.05em; font-family: sans-serif;
  }
  .digest-body p { margin: 6px 0; color: #cbd5e1; }
  .digest-body li {
    margin: 6px 0 6px 20px; color: #94a3b8; list-style: disc;
  }
  button:hover:not(:disabled) { opacity: 0.9; transform: translateY(-1px); }
`;
