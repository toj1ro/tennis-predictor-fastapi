import { useDraggable } from '@dnd-kit/core'
import PlayerPhoto from './PlayerPhoto'

function DraggableCard({ player, position, disabled, onPick }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `player-${player.id}`,
    data: { player },
    disabled,
  })

  return (
    <button
      ref={setNodeRef}
      className={`card ${isDragging ? 'dragging' : ''} ${disabled ? 'used' : ''}`}
      onClick={() => !disabled && onPick(player)}
      {...listeners}
      {...attributes}
    >
      <PlayerPhoto player={player} className="card-photo" />
      <div className="card-info">
        <span className="card-rank">#{position}</span>
        <span className="card-name">{player.name}</span>
        <span className="card-country">{player.country}</span>
      </div>
    </button>
  )
}

export default function PlayerGallery({ players, usedIds, onPick }) {
  return (
    <section className="gallery">
      <h2>Players — drag onto the court (or click to seat)</h2>
      <div className="grid">
        {players.map((p, i) => (
          <DraggableCard
            key={p.id}
            player={p}
            position={i + 1}
            disabled={usedIds.includes(p.id)}
            onPick={onPick}
          />
        ))}
      </div>
    </section>
  )
}
