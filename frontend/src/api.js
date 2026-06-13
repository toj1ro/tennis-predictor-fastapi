const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const photoUrl = (path) => `${API_URL}${path}`

export async function getPlayers() {
  const res = await fetch(`${API_URL}/players`)
  if (!res.ok) throw new Error(`Failed to load players (${res.status})`)
  return res.json()
}

export async function predictMatch(player1_id, player2_id) {
  const res = await fetch(`${API_URL}/predict/match`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ player1_id, player2_id }),
  })
  if (!res.ok) throw new Error(`Prediction failed (${res.status})`)
  return res.json()
}
