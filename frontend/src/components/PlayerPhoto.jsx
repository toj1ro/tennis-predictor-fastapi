import { useState } from 'react'
import { photoUrl } from '../api'

// Portrait image with a graceful initials/country fallback when the photo
// file is missing (the backend serves real photos from /static/players).
export default function PlayerPhoto({ player, className }) {
  const [failed, setFailed] = useState(false)
  const initials = player.name
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  if (failed) {
    return (
      <div className={`photo placeholder ${className || ''}`} aria-label={player.name}>
        <span className="initials">{initials}</span>
        <span className="ph-country">{player.country}</span>
      </div>
    )
  }
  return (
    <img
      className={`photo ${className || ''}`}
      src={photoUrl(player.photo)}
      alt={player.name}
      draggable={false}
      onError={() => setFailed(true)}
    />
  )
}
