import { useEffect, useState } from 'react'
import { DndContext, DragOverlay, PointerSensor, useSensor, useSensors } from '@dnd-kit/core'
import { getPlayers, predictMatch } from './api'
import PlayerGallery from './components/PlayerGallery'
import TennisCourt from './components/TennisCourt'
import PlayerPhoto from './components/PlayerPhoto'

export default function App() {
  const [players, setPlayers] = useState([])
  const [slots, setSlots] = useState({ 1: null, 2: null })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [activePlayer, setActivePlayer] = useState(null)

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } })
  )

  useEffect(() => {
    getPlayers().then(setPlayers).catch((e) => setError(e.message))
  }, [])

  // Auto-predict once both slots are filled
  useEffect(() => {
    if (!slots[1] || !slots[2]) {
      setResult(null)
      return
    }
    // bring the court (with the fill animation + confetti) into view
    window.scrollTo({ top: 0, behavior: 'smooth' })
    let cancelled = false
    setLoading(true)
    setError(null)
    predictMatch(slots[1].id, slots[2].id)
      .then((r) => !cancelled && setResult(r))
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false))
    return () => { cancelled = true }
  }, [slots])

  const seat = (player) => {
    setSlots((s) => {
      if (s[1]?.id === player.id || s[2]?.id === player.id) return s
      if (!s[1]) return { ...s, 1: player }
      if (!s[2]) return { ...s, 2: player }
      return { ...s, 2: player } // both full: replace player 2
    })
  }

  const removeFromSlot = (side) => setSlots((s) => ({ ...s, [side]: null }))
  const reset = () => { setSlots({ 1: null, 2: null }); setResult(null) }

  const onDragStart = (e) => setActivePlayer(e.active.data.current?.player ?? null)
  const onDragEnd = (e) => {
    setActivePlayer(null)
    const player = e.active.data.current?.player
    const over = e.over?.id
    if (!player || !over) return
    if (over === 'slot-1' || over === 'slot-2') {
      const side = over === 'slot-1' ? 1 : 2
      setSlots((s) => {
        const other = side === 1 ? 2 : 1
        if (s[other]?.id === player.id) return { ...s, [other]: null, [side]: player }
        return { ...s, [side]: player }
      })
    }
  }

  const usedIds = [slots[1]?.id, slots[2]?.id].filter(Boolean)

  return (
    <DndContext sensors={sensors} onDragStart={onDragStart} onDragEnd={onDragEnd}>
      <div className="app">
        <header>
          <h1>🎾 Wimbledon 2026 — Match Predictor</h1>
          <p className="sub">
            Drag two players onto the grass court to see the predicted outcome.
            ATP men · model & stats as of the 2024 ATP dataset.
          </p>
        </header>

        {error && <div className="error">⚠️ {error}</div>}

        <TennisCourt slots={slots} result={result} loading={loading} onRemove={removeFromSlot} />

        <div className="actions">
          <button className="reset" onClick={reset} disabled={!slots[1] && !slots[2]}>
            Reset court
          </button>
        </div>

        <PlayerGallery players={players} usedIds={usedIds} onPick={seat} />

        <DragOverlay>
          {activePlayer ? (
            <div className="card drag-ghost">
              <PlayerPhoto player={activePlayer} className="card-photo" />
              <div className="card-info">
                <span className="card-name">{activePlayer.name}</span>
              </div>
            </div>
          ) : null}
        </DragOverlay>
      </div>
    </DndContext>
  )
}
