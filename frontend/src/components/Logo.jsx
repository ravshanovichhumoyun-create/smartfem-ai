import { Sprout } from 'lucide-react'
import { Link } from 'react-router-dom'

/** Logo: yashil belgi + nom. light=true bo'lsa oq (qorong'i fon uchun). */
export default function Logo({ light = false }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2 text-lg font-bold ${light ? 'text-white' : 'text-text'}`}>
      <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-white"><Sprout size={18} /></span>
      Agro Platforma
    </Link>
  )
}
