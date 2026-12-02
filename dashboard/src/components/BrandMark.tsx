interface BrandMarkProps {
  compact?: boolean;
}

export function BrandMark({ compact = false }: BrandMarkProps) {
  return (
    <span className={`brand-lockup${compact ? ' brand-lockup--compact' : ''}`}>
      <svg className="brand-symbol" viewBox="0 0 42 42" fill="none" aria-hidden="true">
        <path d="M21 3.8c9.5 0 17.2 7.7 17.2 17.2S30.5 38.2 21 38.2 3.8 30.5 3.8 21 11.5 3.8 21 3.8Z" stroke="currentColor" strokeWidth="1.2" opacity=".3" />
        <path d="M29.9 15.8a10.3 10.3 0 1 0 .5 10.1" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
        <path d="M12 21h17.5" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
        <circle cx="30.5" cy="21" r="2.7" fill="currentColor" />
      </svg>
      {!compact && <span className="brand-word">eilo<span className="brand-word__suffix">/agent</span></span>}
    </span>
  );
}
