/** Bir nechta variantdan tanlash tugmalari (til, rejim). */
export default function Segmented({ label, icon: Icon, value, options, onChange }) {
  return (
    <div>
      <p className="mb-2 flex items-center gap-2 text-sm font-semibold"><Icon size={16} className="text-brand" />{label}</p>
      <div role="radiogroup" aria-label={label} className="grid gap-1 rounded-xl bg-ink/5 p-1 text-sm font-semibold" style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}>
        {options.map((o) => (
          <button key={o.value} role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
            className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 transition ${value === o.value ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>
            {o.icon && <o.icon size={15} className="hidden shrink-0 sm:block" />}<span className="break-words text-center leading-tight">{o.label}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
