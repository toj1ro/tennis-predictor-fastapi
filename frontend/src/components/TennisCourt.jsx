import { useEffect, useRef, useState } from 'react'
import { useDroppable } from '@dnd-kit/core'
import confetti from 'canvas-confetti'
import PlayerPhoto from './PlayerPhoto'

const FILL_MS = 900 // keep in sync with .prob-fill transition

function fireConfetti(el) {
  if (!el) return
  const r = el.getBoundingClientRect()
  const origin = {
    x: (r.left + r.width / 2) / window.innerWidth,
    y: (r.top + r.height * 0.45) / window.innerHeight,
  }
  const colors = ['#c9a227', '#ffd95e', '#ffffff', '#2e7d32', '#66bb6a']
  confetti({ particleCount: 110, spread: 75, startVelocity: 48, ticks: 220, origin, colors })
  setTimeout(() => confetti({
    particleCount: 60, spread: 110, startVelocity: 35, ticks: 200, origin, colors,
  }), 150)
}

function Slot({ slotId, player, side, result, onRemove }) {
  const { setNodeRef, isOver } = useDroppable({ id: slotId })

  const isWinner = result && result.predicted_winner === side
  const prob = result
    ? side === 1 ? result.player1_win_prob : result.player2_win_prob
    : null

  // Animate the fill from 0 -> target each time a new result arrives
  const [w, setW] = useState(0)
  useEffect(() => {
    if (prob == null) { setW(0); return }
    setW(0)
    let raf2
    const raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(() => setW(prob * 100))
    })
    return () => { cancelAnimationFrame(raf1); if (raf2) cancelAnimationFrame(raf2) }
  }, [result, prob])

  return (
    <div
      ref={setNodeRef}
      className={[
        'slot', `slot-${side}`,
        isOver ? 'over' : '',
        player ? 'filled' : 'empty',
        result ? (isWinner ? 'winner' : 'loser') : '',
      ].join(' ')}
    >
      {player ? (
        <div className="seated" onClick={() => onRemove(side)} title="Click to remove">
          <PlayerPhoto player={player} className="seated-photo" />
          <div className="seated-name">{player.name}</div>
          {prob != null && (
            <div className="prob">
              <div className="prob-bar">
                <div className="prob-fill" style={{ width: `${w}%` }} />
              </div>
              <span className="prob-pct">{(prob * 100).toFixed(1)}%</span>
            </div>
          )}
          {result && (
            <div className={`crown ${isWinner ? '' : 'crown-empty'}`}>
              {isWinner ? '🏆 Predicted winner' : ' '}
            </div>
          )}
        </div>
      ) : (
        <div className="slot-hint">Drop player {side} here</div>
      )}
    </div>
  )
}

export default function TennisCourt({ slots, result, loading, onRemove }) {
  const courtRef = useRef(null)

  // Fire confetti from the winner once the fill animation has played
  useEffect(() => {
    if (!result) return
    const sel = result.predicted_winner === 1 ? '.slot-1' : '.slot-2'
    const t = setTimeout(() => {
      fireConfetti(courtRef.current?.querySelector(sel))
    }, FILL_MS + 120)
    return () => clearTimeout(t)
  }, [result])

  return (
    <section className="court-wrap">
      <div className="court" ref={courtRef}>
        <Slot slotId="slot-1" side={1} player={slots[1]} result={result} onRemove={onRemove} />
        <div className="net"><span className="net-label">{loading ? '…' : 'VS'}</span></div>
        <Slot slotId="slot-2" side={2} player={slots[2]} result={result} onRemove={onRemove} />
      </div>
    </section>
  )
}
