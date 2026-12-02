import { useEffect, useMemo, useState } from 'react';
import { BrandMark } from '../components/BrandMark';
import { Icon } from '../components/Icon';

interface InjectedWallet {
  request: (args: { method: string; params?: unknown[] }) => Promise<unknown>;
  on?: (event: string, callback: (...args: unknown[]) => void) => void;
  removeListener?: (event: string, callback: (...args: unknown[]) => void) => void;
}

declare global {
  interface Window {
    ethereum?: InjectedWallet;
  }
}

function formatAddress(address: string) {
  return `${address.slice(0, 6)}…${address.slice(-4)}`;
}

function resolveDestination(rawValue: string | undefined) {
  if (!rawValue?.trim()) return { url: null, error: null };
  try {
    const url = new URL(rawValue.trim());
    if (url.protocol !== 'https:') return { url: null, error: 'The client-chat destination must use HTTPS.' };
    return { url: url.href, error: null };
  } catch {
    return { url: null, error: 'Add a valid absolute HTTPS URL to VITE_CLIENT_CHAT_URL.' };
  }
}

export function ChatGatePage() {
  const destination = useMemo(() => resolveDestination(import.meta.env.VITE_CLIENT_CHAT_URL), []);
  const [account, setAccount] = useState<string | null>(null);
  const [chainId, setChainId] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const wallet = window.ethereum;
    if (!wallet) return;

    const onAccountsChanged = (value: unknown) => {
      const accounts = Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
      setAccount(accounts[0] ?? null);
    };
    const onChainChanged = (value: unknown) => setChainId(typeof value === 'string' ? value : null);

    void wallet.request({ method: 'eth_accounts' }).then(onAccountsChanged).catch(() => undefined);
    void wallet.request({ method: 'eth_chainId' }).then(onChainChanged).catch(() => undefined);
    wallet.on?.('accountsChanged', onAccountsChanged);
    wallet.on?.('chainChanged', onChainChanged);

    return () => {
      wallet.removeListener?.('accountsChanged', onAccountsChanged);
      wallet.removeListener?.('chainChanged', onChainChanged);
    };
  }, []);

  async function connectWallet() {
    const wallet = window.ethereum;
    setError('');
    if (!wallet) {
      setError('No injected wallet was detected. Open this page in a wallet-enabled browser, such as MetaMask, then try again.');
      return;
    }
    setConnecting(true);
    try {
      const result = await wallet.request({ method: 'eth_requestAccounts' });
      const accounts = Array.isArray(result) ? result.filter((item): item is string => typeof item === 'string') : [];
      if (!accounts[0]) throw new Error('No account was returned by the wallet.');
      setAccount(accounts[0]);
      const chain = await wallet.request({ method: 'eth_chainId' }).catch(() => null);
      setChainId(typeof chain === 'string' ? chain : null);
    } catch (cause) {
      const code = typeof cause === 'object' && cause !== null && 'code' in cause ? (cause as { code?: number }).code : undefined;
      setError(code === 4001 ? 'Connection request was declined in your wallet.' : cause instanceof Error ? cause.message : 'Wallet connection failed. Please try again.');
    } finally {
      setConnecting(false);
    }
  }

  function continueToChat() {
    if (!account || !destination.url) return;
    window.location.assign(destination.url);
  }

  const canContinue = Boolean(account && destination.url);

  return (
    <div className="chat-page">
      <div className="chat-topbar">
        <a href="/" className="brand-link"><BrandMark /></a>
        <a href="/" className="back-link"><Icon name="arrow" size={15} /> <span>Back to dashboard</span></a>
      </div>
      <main className="chat-main">
        <div className="chat-context">
          <span className="eyebrow"><span className="eyebrow-bar" /> EILO AGENT · CLIENT ACCESS</span>
          <h1>Your conversation<br /><span>starts with you.</span></h1>
          <p>Connect the wallet you’ll use with the Eilo client chat. Your account stays in your wallet; this page never asks for a seed phrase or private key.</p>
          <div className="chat-context__rule" />
          <div className="chat-context__note"><span className="note-glyph"><Icon name="shield" size={17} /></span><span><strong>Keep control of your keys.</strong><small>Wallet connection is requested only when you press the button.</small></span></div>
        </div>

        <section className="wallet-panel" aria-labelledby="wallet-title">
          <div className="wallet-panel__top"><span className="wallet-panel__code">ACCESS / 01</span><span className="wallet-panel__mode"><span /> WALLET ENTRY</span></div>
          <div className="wallet-emblem"><div className="wallet-emblem__orbit" /><div className="wallet-emblem__core"><Icon name="wallet" size={26} /></div><span className="wallet-emblem__node" /></div>
          <span className="eyebrow wallet-eyebrow">CLIENT CHAT GATE</span>
          <h2 id="wallet-title">Connect your wallet</h2>
          <p className="wallet-panel__copy">Use an EIP-1193 compatible injected wallet to continue to the client chat.</p>

          {account ? (
            <div className="connected-account">
              <div className="connected-account__icon"><Icon name="check" size={18} /></div>
              <span><small>CONNECTED ACCOUNT</small><strong>{formatAddress(account)}</strong></span>
              <span className="connected-account__chain">{chainId ? chainId.toUpperCase() : 'WALLET'}</span>
            </div>
          ) : (
            <button className="button button-primary wallet-connect-button" onClick={() => void connectWallet()} disabled={connecting}>
              <Icon name="wallet" size={17} /> {connecting ? 'Waiting for wallet…' : 'Connect wallet'} <Icon name="arrow" size={16} />
            </button>
          )}

          {error && <p className="wallet-error" role="alert">{error}</p>}

          <div className={`destination-state${destination.error ? ' destination-state--error' : ''}`}>
            <span className="destination-state__dot" />
            <span>{destination.url ? `Chat destination ready · ${new URL(destination.url).host}` : destination.error ?? 'External chat destination is not configured yet.'}</span>
          </div>

          {account && (
            <button className="button button-secondary continue-button" onClick={continueToChat} disabled={!canContinue}>
              {canContinue ? 'Continue to client chat' : 'Chat destination not configured'} <Icon name="arrow" size={16} />
            </button>
          )}
          {!destination.url && !destination.error && <p className="destination-help">Set <code>VITE_CLIENT_CHAT_URL</code> to an HTTPS chat-app URL, then rebuild to enable the redirect.</p>}

          <div className="wallet-disclaimer"><Icon name="shield" size={14} /><p>This frontend connects an account only. It does not sign or verify a login challenge; production access needs signature verification in the chat service.</p></div>
        </section>
      </main>
      <footer className="chat-footer"><span>SECURE BY DESIGN · PRIVATE KEYS NEVER REQUESTED</span><a href="https://ethereum.org/en/wallets/" target="_blank" rel="noreferrer">Wallet safety <Icon name="external" size={13} /></a></footer>
    </div>
  );
}
