import { useCallback, useEffect, useRef, useState } from 'react'
import { Camera, Check, RotateCcw, SwitchCamera, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { mediaErrorKey } from '../lib/media'
import { ErrorNote } from './ui'

/** Kamera oynasi: kompyuterda veb-kamera, telefonda orqa kamera. Kadr olish -> ko'rish -> "Ishlatish" yoki "Qayta olish". */
export default function CameraCapture({ onCapture, onClose }) {
  const { t } = useTranslation()
  const video = useRef()
  const stream = useRef(null)
  const [facing, setFacing] = useState('environment')
  const [shot, setShot] = useState(null) // { blob, url }
  const [error, setError] = useState('')
  const [ready, setReady] = useState(false)

  const stop = () => { stream.current?.getTracks().forEach((tr) => tr.stop()); stream.current = null }

  const start = useCallback(async (mode) => {
    stop(); setReady(false); setError('')
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: mode }, width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false })
      if (video.current) { video.current.srcObject = stream.current; await video.current.play(); setReady(true) }
    } catch (e) { setError(t(`assistant.err.${mediaErrorKey(e, 'camera')}`)) }
  }, [t])

  useEffect(() => { start(facing); return stop }, [facing, start])
  useEffect(() => () => shot && URL.revokeObjectURL(shot.url), [shot])
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const take = () => {
    const v = video.current
    const canvas = document.createElement('canvas')
    canvas.width = v.videoWidth; canvas.height = v.videoHeight
    canvas.getContext('2d').drawImage(v, 0, 0)
    canvas.toBlob((blob) => blob && setShot({ blob, url: URL.createObjectURL(blob) }), 'image/jpeg', 0.9)
  }
  const retake = () => { setShot(null); start(facing) }
  const use = () => { stop(); onCapture(new File([shot.blob], 'camera.jpg', { type: 'image/jpeg' })) }

  return (
    <div role="dialog" aria-modal="true" className="fixed inset-0 z-[70] flex flex-col bg-black/90 p-3 sm:items-center sm:justify-center sm:p-6">
      <div className="relative mx-auto flex min-h-0 w-full max-w-2xl flex-1 flex-col overflow-hidden rounded-2xl bg-black sm:flex-none">
        <button onClick={onClose} aria-label={t('common.close')} className="absolute right-3 top-3 z-10 rounded-full bg-black/50 p-2 text-white"><X size={18} /></button>
        <div className="relative min-h-0 flex-1 bg-black sm:aspect-video sm:flex-none">
          {shot ? <img src={shot.url} alt="" className="h-full w-full object-contain" />
            : <video ref={video} playsInline muted className="h-full w-full object-contain" />}
          {!shot && !ready && !error && <p className="absolute inset-0 grid place-items-center text-sm text-white/70">{t('assistant.cameraStarting')}</p>}
        </div>
        {error && <div className="p-3"><ErrorNote text={error} /></div>}
        <div className="flex items-center justify-center gap-4 bg-black p-4">
          {shot ? (
            <>
              <button onClick={retake} className="btn-ghost"><RotateCcw size={16} />{t('assistant.retake')}</button>
              <button onClick={use} className="btn-primary"><Check size={16} />{t('assistant.usePhoto')}</button>
            </>
          ) : (
            <>
              <span className="w-10" />
              <button onClick={take} disabled={!ready} aria-label={t('assistant.capture')}
                className="grid h-16 w-16 place-items-center rounded-full border-4 border-white/80 bg-white/20 text-white transition hover:bg-white/30 disabled:opacity-40">
                <Camera size={24} />
              </button>
              <button onClick={() => setFacing(facing === 'environment' ? 'user' : 'environment')} aria-label={t('assistant.switchCamera')}
                className="grid h-10 w-10 place-items-center rounded-full bg-white/15 text-white"><SwitchCamera size={18} /></button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
