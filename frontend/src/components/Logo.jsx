import { Link } from 'react-router-dom'

/** SmartFem AI logosi (public/logo-round.png) + nom. light=true bo'lsa oq matn (qorong'i fon uchun). */
export default function Logo({ light = false, size = 36, name = true, breathe = false }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2.5 text-lg font-bold ${light ? 'text-white' : 'text-text'}`} aria-label="SmartFem AI">
      <img src="/logo-round.png" alt="SmartFem AI" width={size} height={size}
        className={`shrink-0 rounded-full shadow-sm ring-2 ring-white/30 ${breathe ? 'animate-breathe motion-reduce:animate-none' : ''}`} style={{ width: size, height: size }} />
      {name && <span className="whitespace-nowrap">SmartFem <span className={light ? 'text-accent' : 'text-brand'}>AI</span></span>}
    </Link>
  )
}
