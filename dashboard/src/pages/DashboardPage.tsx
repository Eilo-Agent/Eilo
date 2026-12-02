import { BrandMark } from '../components/BrandMark';
import { Icon } from '../components/Icon';

const repo = 'https://github.com/Eilo-Agent/Eilo';

const utilities = [
  {
    icon: 'plug' as const,
    title: 'Provider setup',
    description: 'Point the Eilo gateway at Ollama, LM Studio, or another OpenAI-compatible endpoint.',
    tag: 'LOCAL FIRST',
    href: `${repo}/blob/main/LOCAL_PROVIDER.md`,
  },
  {
    icon: 'cpu' as const,
    title: 'Model mapping',
    description: 'Keep an Eilo-facing model alias while swapping the upstream model behind it.',
    tag: 'CONFIGURATION',
    href: `${repo}/blob/main/LOCAL_PROVIDER.md#configure-another-backend`,
  },
  {
    icon: 'shield' as const,
    title: 'Safety & approvals',
    description: 'Review permission boundaries before exposing agent tools to a hosted audience.',
    tag: 'CONTROL',
    href: `${repo}/tree/main/security`,
  },
  {
    icon: 'book' as const,
    title: 'Project handbook',
    description: 'Browse Eilo’s instructions, workflows, capability notes, and evaluations.',
    tag: 'DOCUMENTATION',
    href: repo,
  },
];

const ecosystems = [
  {
    index: '01',
    name: 'Ollama',
    category: 'LOCAL INFERENCE',
    description: 'Run the current starter model on your own machine.',
    href: 'https://ollama.com/library/qwen3.5:4b',
    mark: 'O',
  },
  {
    index: '02',
    name: 'Kaggle',
    category: 'MODEL EVALUATION',
    description: 'Compare candidate models in finite notebook sessions.',
    href: 'https://www.kaggle.com/',
    mark: 'K',
  },
  {
    index: '03',
    name: 'Hugging Face',
    category: 'MODEL HUB + DEMOS',
    description: 'Explore the model card and lightweight demo options.',
    href: 'https://huggingface.co/Qwen/Qwen3.5-4B',
    mark: 'H',
  },
  {
    index: '04',
    name: 'Modal',
    category: 'HOSTED INFERENCE',
    description: 'A planned route for a separately budgeted vLLM deployment.',
    href: 'https://modal.com/',
    mark: 'M',
  },
  {
    index: '05',
    name: 'Theta EdgeCloud',
    category: 'EDGE INFERENCE',
    description: 'An alternative inference candidate; check account pricing first.',
    href: 'https://www.thetaedgecloud.com/',
    mark: 'θ',
  },
];

function Sidebar() {
  return (
    <aside className="sidebar">
      <a className="brand-link" href="/" aria-label="Eilo-Agent dashboard home">
        <BrandMark />
      </a>
      <div className="sidebar-kicker">CONTROL PLANE</div>
      <nav className="side-nav" aria-label="Dashboard sections">
        <a className="side-nav__item is-active" href="#overview"><Icon name="grid" /> <span>Overview</span><span className="nav-indicator" /></a>
        <a className="side-nav__item" href="#models"><Icon name="cpu" /> <span>Models & providers</span></a>
        <a className="side-nav__item" href="#utilities"><Icon name="terminal" /> <span>Utilities</span></a>
        <a className="side-nav__item" href="#ecosystem"><Icon name="nodes" /> <span>Ecosystem</span></a>
      </nav>
      <div className="sidebar-spacer" />
      <a className="sidebar-chat-card" href="/chat">
        <span className="chat-card__icon"><Icon name="wallet" size={17} /></span>
        <span><strong>Client chat</strong><small>Wallet-gated entry</small></span>
        <Icon name="arrow" size={15} />
      </a>
      <div className="sidebar-footer">
        <span className="signal-dot" />
        <span>LOCAL-FIRST FRAMEWORK</span>
        <span className="sidebar-version">0.1</span>
      </div>
    </aside>
  );
}

function SectionHeading({ eyebrow, title, detail }: { eyebrow: string; title: string; detail?: string }) {
  return (
    <div className="section-heading">
      <div><span className="eyebrow">{eyebrow}</span><h2>{title}</h2></div>
      {detail && <p>{detail}</p>}
    </div>
  );
}

export function DashboardPage() {
  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-content" id="overview">
        <div className="mobile-topbar"><BrandMark /><a href="/chat" className="mobile-chat-link">Client chat <Icon name="arrow" size={15} /></a></div>
        <div className="page-topline">
          <div className="breadcrumb"><span>WORKSPACE</span><span className="breadcrumb-slash">/</span><strong>OVERVIEW</strong></div>
          <a className="github-link" href={repo} target="_blank" rel="noreferrer"><span className="github-mark">GH</span> <span>Repository</span> <Icon name="external" size={14} /></a>
        </div>

        <section className="hero-section">
          <div className="hero-copy">
            <div className="eyebrow hero-eyebrow"><span className="eyebrow-bar" /> EILO AGENT · SYSTEM OVERVIEW</div>
            <h1>Make intelligence<br /><span>operational.</span></h1>
            <p className="hero-description">A clear control surface for your models, agent utilities, and the infrastructure taking Eilo beyond your machine.</p>
            <div className="hero-actions">
              <a className="button button-primary" href="/chat">Open client chat <Icon name="arrow" size={16} /></a>
              <a className="text-link" href="#models">Explore the stack <Icon name="chevron" size={15} /></a>
            </div>
          </div>
          <div className="hero-signal" aria-hidden="true">
            <div className="signal-grid" />
            <div className="signal-ring signal-ring--outer" />
            <div className="signal-ring signal-ring--middle" />
            <div className="signal-ring signal-ring--inner" />
            <div className="signal-core"><BrandMark compact /></div>
            <span className="signal-node signal-node--a" /><span className="signal-node signal-node--b" /><span className="signal-node signal-node--c" />
            <span className="signal-label signal-label--top">EILO / LOCAL</span>
            <span className="signal-label signal-label--bottom">OPEN SYSTEM · 01</span>
          </div>
        </section>

        <section className="quick-read" aria-label="Project snapshot">
          <div className="quick-read__item"><span className="micro-label">FRAMEWORK</span><strong>Portable agent core</strong><small>Runtime-independent design</small></div>
          <div className="quick-read__item"><span className="micro-label">CURRENT MODEL ALIAS</span><strong className="mono">eilo/qwen3.5-4b</strong><small>Maps to Ollama’s Qwen 3.5 4B</small></div>
          <div className="quick-read__item"><span className="micro-label">GATEWAY SURFACE</span><strong className="mono">OpenAI-compatible</strong><small>Non-streaming API · local-first</small></div>
        </section>

        <section className="model-section" id="models">
          <SectionHeading eyebrow="01 / MODEL & PROVIDER" title="Know what’s running." detail="Reference configuration from the repository. This dashboard does not probe a live inference endpoint." />
          <div className="model-grid">
            <article className="model-card model-card--primary">
              <div className="card-topline"><span className="status-mark"><span className="status-pulse" /> DEFAULT ROUTE</span><span className="card-index">E / 01</span></div>
              <div className="model-title-row"><div className="model-avatar"><Icon name="cpu" size={21} /></div><div><h3>Qwen3.5 · 4B</h3><p>Open-weight starter model</p></div></div>
              <div className="model-id-block"><span className="micro-label">EILO MODEL ID</span><code>eilo/qwen3.5-4b</code></div>
              <div className="model-card-bottom"><span>Upstream mapping</span><code>qwen3.5:4b</code><a href="https://ollama.com/library/qwen3.5:4b" target="_blank" rel="noreferrer" aria-label="View Qwen model in Ollama"><Icon name="external" size={15} /></a></div>
            </article>
            <article className="provider-card">
              <div className="provider-card__heading"><div><span className="eyebrow">PROVIDER LAYER</span><h3>Eilo Gateway</h3></div><span className="provider-pill">LOCAL-FIRST</span></div>
              <p className="provider-copy">An Eilo-owned API facade maps stable model IDs to a local or hosted OpenAI-compatible upstream.</p>
              <div className="endpoint-line"><span className="endpoint-led" /><code>127.0.0.1:8000/v1</code><span className="endpoint-note">DEFAULT</span></div>
              <div className="provider-footnote"><Icon name="shield" size={14} /><span>Loopback by default · not monitored from this dashboard</span></div>
              <a className="provider-doc-link" href={`${repo}/blob/main/LOCAL_PROVIDER.md`} target="_blank" rel="noreferrer">Provider guide <Icon name="arrow" size={15} /></a>
            </article>
          </div>
          <div className="capability-strip">
            <div><span className="strip-glyph"><Icon name="terminal" size={16} /></span><span><strong>GET /v1/models</strong><small>Alias discovery</small></span></div>
            <span className="strip-divider" />
            <div><span className="strip-glyph"><Icon name="spark" size={16} /></span><span><strong>POST /v1/chat/completions</strong><small>Chat + tool passthrough</small></span></div>
            <span className="strip-divider" />
            <div className="stream-state"><span className="stream-state__dot" /><span><strong>Streaming</strong><small>Not implemented yet</small></span></div>
          </div>
        </section>

        <section className="utilities-section" id="utilities">
          <SectionHeading eyebrow="02 / AGENT UTILITIES" title="The useful parts, close by." detail="Fast paths into the working pieces of the Eilo repository." />
          <div className="utility-list">
            {utilities.map((item, index) => (
              <a key={item.title} className="utility-row" href={item.href} target="_blank" rel="noreferrer">
                <span className="utility-number">0{index + 1}</span>
                <span className="utility-icon"><Icon name={item.icon} size={18} /></span>
                <span className="utility-content"><strong>{item.title}</strong><small>{item.description}</small></span>
                <span className="utility-tag">{item.tag}</span>
                <Icon name="external" size={16} className="utility-arrow" />
              </a>
            ))}
          </div>
        </section>

        <section className="ecosystem-section" id="ecosystem">
          <SectionHeading eyebrow="03 / CONNECTED ECOSYSTEM" title="Choose the right surface." detail="Evaluation, demos, and hosted inference are different jobs. Follow the project roadmap before moving workloads." />
          <div className="ecosystem-grid">
            {ecosystems.map((item) => (
              <a key={item.name} className="ecosystem-card" href={item.href} target="_blank" rel="noreferrer">
                <div className="ecosystem-card__top"><span className="ecosystem-mark">{item.mark}</span><span className="ecosystem-index">{item.index}</span></div>
                <span className="ecosystem-category">{item.category}</span>
                <strong>{item.name}</strong>
                <p>{item.description}</p>
                <span className="ecosystem-visit">Explore <Icon name="external" size={14} /></span>
              </a>
            ))}
          </div>
          <div className="roadmap-note"><span className="roadmap-note__line" /><Icon name="shield" size={16} /><p><strong>Hosted service is a separate milestone.</strong> Eilo’s current gateway is loopback-only. Add authentication, usage limits, secure secrets, and persistent storage before serving public traffic.</p><a href={`${repo}/blob/main/HOSTED_DEPLOYMENT_PLAN.md`} target="_blank" rel="noreferrer">Read roadmap <Icon name="arrow" size={14} /></a></div>
        </section>

        <footer className="page-footer"><BrandMark compact /><span>Built for reliable agents, not model lock-in.</span><a href={repo} target="_blank" rel="noreferrer">Eilo-Agent <Icon name="external" size={13} /></a></footer>
      </main>
    </div>
  );
}
